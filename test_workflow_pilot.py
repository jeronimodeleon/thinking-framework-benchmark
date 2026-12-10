"""Verify the triage endpoints, matched intervention, and call recovery."""

from contextlib import nullcontext, redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from model_api import ModelRequestError, make_client
from test_workflow_eval import fixture_plan
from workflow_analysis import summarize_trials
from workflow_diagnostics import handoff_packet, replay_plan, summarize_handoffs
from workflow_eval import evaluate, main, scripted_reply
from workflow_runtime import attempt_totals, decode_answer, recorded_call


PILOT = ["--split", "research", "--design", "focal", "--comparison", "stage_assignment"]
MODEL = "openai:test-candidate"
JUDGE = "anthropic:test-judge"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def evidence_policy(request, properties):
    if "findings" not in properties:
        record = request["evidence"][0]
        return {"answer": f"{record['id']}: {record['text']}"}
    notes = "\n".join(note["answer"] for note in request["handoffs"])
    expand = "T12: +5 points," in notes
    return {"answer": "Applied the replication threshold.", "decision": "expand" if expand else "continue_pilot",
            "citations": ["R1", "R2"], "findings": ["T11", "T12"] if expand else ["T11"]}


class PilotTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.output = Path(directory.name) / "run.json"
        self.argv = ["run", *PILOT, "--model", MODEL, "--output", str(self.output)]

    def cli(self, argv, *, client=None, status=0):
        out, err = StringIO(), StringIO()
        with (patch("sys.argv", ["workflow_eval.py", *argv]),
              patch("workflow_eval.make_client", side_effect=client or AssertionError("Unexpected model client.")),
              redirect_stdout(out), redirect_stderr(err)):
            if status:
                with self.assertRaises(SystemExit) as exit_status:
                    main()
                self.assertEqual(exit_status.exception.code, status, err.getvalue())
            else:
                main()
        return out.getvalue()

    def test_constant_choice_fails_paired_variants(self):
        cases, cards, plan = fixture_plan(split="research", comparison="stage_assignment")

        def always_expand(request, properties):
            reply = evidence_policy(request, properties)
            if "findings" in properties:
                reply.update(decision="expand", findings=["T11", "T12"])
            return reply

        results = evaluate(plan, cases, cards, always_expand, None)
        summary, _, contrasts = summarize_trials(plan, results)
        self.assertEqual([row["objective_passed"] for row in summary], [1, 1])
        self.assertEqual([row["observed_variant_groups"] for row in summary], [1, 1])
        self.assertEqual([row["passed_variant_groups"] for row in summary], [0, 0])
        self.assertEqual(contrasts[0]["paired_variant_success"]["matched_trials"], 1)
        partial = [row for row in results if row is not results[-1]]
        _, _, contrasts = summarize_trials(plan, partial)
        self.assertEqual(contrasts[0]["paired_variant_success"]["matched_trials"], 0)
        self.assertEqual(contrasts[0]["paired_variant_success"]["planned_trials"], 1)

    def test_parallel_failure_keeps_either_sibling_and_resume_reuses_it(self):
        for failed, sibling in (("R1", "R2"), ("R2", "R1")):
            with self.subTest(failed=failed):
                self.output.unlink(missing_ok=True)
                calls = []

                def complete(request, properties):
                    stage = request["stage"]
                    calls.append(stage)
                    if stage == f"researcher:{failed}" and calls.count(stage) == 1:
                        raise ModelRequestError("Scripted worker transport failure.")
                    return evidence_policy(request, properties)

                self.cli(self.argv, client=lambda *_, **__: complete, status=2)
                stopped = read(self.output)
                row = stopped["results"][0]
                self.assertEqual(row["status"], "request_error")
                self.assertEqual(row["stages"]["final"], [])
                self.assertEqual([event["stage"] for event in row["trace"]], [f"researcher:{sibling}"])
                self.assertEqual(len(calls), 2)
                self.assertEqual(sum(group["unstarted_trials"] for group in stopped["summary"]), 3)
                self.cli([*self.argv, "--resume"], client=lambda *_, **__: complete)
                resumed = read(self.output)
                self.assertEqual(resumed["id"], stopped["id"])
                self.assertEqual(resumed["status"], "completed")
                self.assertEqual(calls.count(f"researcher:{sibling}"), 4)
                self.assertEqual(calls.count(f"researcher:{failed}"), 5)
                self.assertEqual(calls.count("final"), 4)
                self.assertEqual(resumed["resources"]["candidate"]["attempts"], 13)
                self.assertEqual(sum(group["passed_variant_groups"] for group in resumed["summary"]), 2)

    def test_interruption_checkpoints_inflight_call_and_refuses_changed_settings(self):
        def complete(request, properties):
            if request["stage"] == "final":
                artifact = read(self.output)
                stages = artifact["results"][0]["stages"]
                self.assertEqual([stages[slot][0]["status"] for slot in ("worker_1", "worker_2")],
                                 ["completed", "completed"])
                self.assertEqual(stages["final"][0]["status"], "in_progress")
                raise KeyboardInterrupt
            return evidence_policy(request, properties)

        self.cli(self.argv, client=lambda *_, **__: complete, status=130)
        before = self.output.read_bytes()
        self.cli([*self.argv, "--resume", "--max-output-tokens", "1234"], status=2)
        self.assertEqual(before, self.output.read_bytes())

        calls = []

        def finish(request, properties):
            calls.append(request["stage"])
            return evidence_policy(request, properties)

        self.cli([*self.argv, "--resume"], client=lambda *_, **__: finish)
        resumed = read(self.output)
        self.assertEqual(calls[0], "final")
        self.assertEqual(len(calls), 10)
        attempts = resumed["results"][0]["stages"]["final"]
        self.assertEqual([attempt["status"] for attempt in attempts], ["interrupted", "completed"])

    def test_judge_resumes_from_frozen_references_without_candidate_calls(self):
        candidates, judge_requests = [], []

        def complete(request, properties):
            candidates.append(request["stage"])
            return evidence_policy(request, properties)

        def judge(request, properties):
            judge_requests.append(request)
            if len(judge_requests) == 2:
                raise ModelRequestError("Scripted judge transport failure.")
            return scripted_reply(request, properties)

        self.cli([*self.argv, "--judge", JUDGE],
                 client=lambda spec, **_: complete if spec == MODEL else judge, status=2)
        stopped = read(self.output)
        self.assertEqual(stopped["status"], "interrupted")
        self.assertEqual(len(candidates), 12)
        self.assertTrue(all(row["status"] == "completed" for row in stopped["results"]))
        self.assertEqual(sum("grade" in row for row in stopped["results"]), 1)

        def judge_client(spec, **_):
            self.assertEqual(spec, JUDGE)
            return judge

        self.cli(["grade", str(self.output), "--judge", JUDGE], client=judge_client)
        resumed = read(self.output)
        self.assertEqual(resumed["status"], "completed")
        self.assertEqual(len(candidates), 12)
        self.assertEqual(len(judge_requests), 5)
        self.assertTrue(all("grade" in row for row in resumed["results"]))
        self.assertEqual(judge_requests[1], judge_requests[2])
        self.assertEqual(set(judge_requests[0]), {"task", "evidence", "answer", "rubric", "instruction"})
        self.assertEqual(stopped["resources"]["candidate"], resumed["resources"]["candidate"])
        self.assertEqual(stopped["results"][0]["grade"], resumed["results"][0]["grade"])

    def test_local_case_file_is_frozen_for_resume(self):
        cases, _, _ = fixture_plan(split="research")
        case_file = self.output.with_name("private-cases.json")
        for case in cases.values():
            case["split"] = "confirmation"
        case_file.write_text(json.dumps({"cases": list(cases.values())}), encoding="utf-8")
        argv = [*self.argv, "--case-file", str(case_file), "--split", "confirmation"]
        plan = json.loads(self.cli(["plan", *PILOT, "--case-file", str(case_file), "--split", "confirmation"]))
        self.assertEqual(plan["candidate_calls"], 12)
        self.cli(argv, client=lambda *_, **__: evidence_policy)
        with case_file.open("a", encoding="utf-8") as file:
            file.write("\n")
        self.cli([*argv, "--resume"], status=2)

    def test_blind_packet_reports_labels_and_calibration_separately(self):
        self.cli(self.argv, client=lambda *_, **__: evidence_policy)
        run = read(self.output)
        packet, targets, truth = handoff_packet(run)
        self.assertEqual(json.loads(self.cli(["handoffs", str(self.output)])), packet)
        self.assertEqual(len(packet["items"]), 10)
        submitted = deepcopy(packet)
        labels = dict(zip(targets, ("correct", "missing", "wrong", "conflicting")))
        for item in submitted["items"]:
            self.assertEqual(set(item), {"id", "reference", "handoffs", "label"})
            item["label"] = labels.get(item["id"], truth.get(item["id"]))
        labels_file = self.output.with_name("labels.json")
        labels_file.write_text(json.dumps(submitted), encoding="utf-8")
        report = json.loads(self.cli(["handoffs", str(self.output), "--labels", str(labels_file)]))
        self.assertEqual(report["calibration"]["agreement"], 6)
        self.assertEqual(sum(arm["labeled"] for arm in report["summary"]), 4)
        self.assertEqual(report["contrasts"][0]["handoff_correct"]["matched_trials"], 2)
        self.assertEqual({row["label"] for row in report["trials"]}, set(labels.values()))
        self.assertTrue(all(row["objective"] is True for row in report["trials"]))
        submitted["items"][0]["handoffs"][0]["answer"] = "Changed the observed note."
        with self.assertRaisesRegex(ValueError, "changed handoff packet item"):
            summarize_handoffs(run, packet, targets, truth, submitted)
        run["results"][0]["stages"]["final"] = []
        _, targets, _ = handoff_packet(run)
        self.assertEqual(sum(row["available"] for row in targets.values()), 3)
        self.assertEqual(sum(row["source_note_returned"] for row in targets.values()), 4)

    def test_replay_uses_saved_inputs_and_resumes_only_incomplete_calls(self):
        self.cli(self.argv, client=lambda *_, **__: evidence_policy)
        run = read(self.output)
        plan = json.loads(self.cli(["replay", str(self.output), "--plan"]))
        self.assertEqual(plan["candidate_calls"], 8)
        self.assertEqual(plan["note_source"], "case_evidence")
        self.assertEqual(plan["exclusions"], [])
        for context, trial in zip(plan["contexts"], run["results"]):
            self.assertEqual(context["case"], trial["case"])
            final = trial["stages"]["final"][0]
            case = run["case_references"][context["case"]]
            control = case["handoff_probe"]["replay"]
            present, omitted = (context["requests"][key] for key in ("present", "omitted"))
            self.assertEqual(context["schema"], final["schema"])
            self.assertEqual(present["handoffs"][0], final["request"]["handoffs"][0])
            self.assertEqual({**present, "handoffs": None}, {**final["request"], "handoffs": None})
            self.assertNotEqual(present, omitted)
            restored = deepcopy(present)
            restored["handoffs"][1]["answer"] = restored["handoffs"][1]["answer"].replace(
                control["present_excerpt"], control["omitted_excerpt"], 1,
            )
            self.assertEqual(restored, omitted)

        replay_output = self.output.with_name("replay.json")
        argv = ["replay", str(self.output), "--output", str(replay_output)]
        calls = []

        def complete(request, properties):
            calls.append(request)
            if len(calls) == 3:
                raise ModelRequestError("Scripted replay transport failure.")
            return evidence_policy(request, properties)

        self.cli(argv, client=lambda *_, **__: complete, status=2)
        self.cli([*argv, "--resume"], client=lambda *_, **__: complete)
        replay = read(replay_output)
        self.assertEqual(len(calls), 9)
        self.assertEqual(calls[2], calls[3])
        self.assertEqual(replay["model"], run["model"])
        self.assertEqual(replay["request_settings"], run["request_settings"])
        self.assertEqual(replay["summary"]["completed_pairs"], 4)
        self.assertEqual(replay["summary"]["decision_changes"], 2)
        self.assertEqual(replay["summary"]["present_passed"], 4)
        self.assertEqual(replay["summary"]["omitted_passed"], 4)
        self.assertEqual(replay["summary"]["present_target_selected"], 2)
        self.assertEqual(replay["summary"]["omitted_target_selected"], 0)
        self.assertEqual(replay["summary"]["by_expected_decision_behavior"], {
            "change": {"planned": 2, "completed": 2, "passed": 2},
            "stable": {"planned": 2, "completed": 2, "passed": 2},
        })
        self.assertEqual(read(self.output), run)

    def test_replay_restores_prerequisites_and_discards_natural_note_leakage(self):
        self.cli(self.argv, client=lambda *_, **__: evidence_policy)
        run = read(self.output)
        generated_notes = [
            "R2 describes independent randomized work. Its measured T12 gain was five percentage points.",
            "The initial register supplied no usable trial results.",
        ]
        for trial, note in zip(run["results"], generated_notes):
            trial["stages"]["final"][0]["request"]["handoffs"][0]["answer"] = note
        plan = replay_plan(run)
        self.assertEqual(plan["candidate_calls"], 8)
        self.assertEqual(plan["exclusions"], [])
        for context in plan["contexts"]:
            first_record = run["case_references"][context["case"]]["evidence"][0]
            expected = f"{first_record['id']}: {first_record['text']}"
            for request in context["requests"].values():
                self.assertEqual(request["handoffs"][0]["answer"], expected)


class ProviderMeasurementTests(unittest.TestCase):
    def test_provider_usage_and_truncation_are_retained_outside_answer_schema(self):
        properties = {"answer": {"type": "string"}}
        payload = {"stage": "final", "task": "Summarize evidence."}
        examples = {
            "openai": {
                "output": [{"type": "message", "content": [{"type": "output_text", "text": '{"answer": "Done"}'}]}],
                "status": "completed", "usage": {"input_tokens": 24, "output_tokens": 5,
                                                 "output_tokens_details": {"reasoning_tokens": 2}},
            },
            "anthropic": {
                "content": [{"type": "text", "text": '{"answer": "Done'}], "stop_reason": "max_tokens",
                "usage": {"input_tokens": 18, "output_tokens": 5, "cache_read_input_tokens": 3},
            },
        }
        for provider, data in examples.items():
            result = {"id": "response-1", "model": "test-snapshot", **data}
            with self.subTest(provider=provider), patch.dict(
                "os.environ", {"OPENAI_API_KEY": "mock", "ANTHROPIC_API_KEY": "mock"},
            ), patch("model_api.urlopen", side_effect=lambda *_a, **_kw: StringIO(json.dumps(result))) as request:
                complete = make_client(f"{provider}:test-snapshot", max_tokens=256)
                attempts = []
                attempt = recorded_call(complete, payload, properties, lambda reply: decode_answer(reply, properties),
                                        attempts, nullcontext)
                self.assertEqual(attempt["provider"]["model"], "test-snapshot")
                self.assertEqual(attempt["provider"]["usage"], data["usage"])
                outgoing = json.loads(request.call_args.args[0].data)
                totals = attempt_totals(attempts)["usage_by_model"][0]
                self.assertEqual(totals["tokens"]["output_tokens"], {"total": 5, "responses": 1})
                if provider == "openai":
                    self.assertEqual(attempt["status"], "completed")
                    self.assertEqual(attempt["output"], {"answer": "Done"})
                    self.assertEqual(outgoing["max_output_tokens"], 256)
                    self.assertEqual(totals["tokens"]["output_tokens_details.reasoning_tokens"]["total"], 2)
                else:
                    self.assertEqual(attempt["status"], "invalid_output")
                    self.assertEqual(attempt["provider"]["stop_reason"], "max_tokens")
                    self.assertEqual(outgoing["max_tokens"], 256)
                    self.assertEqual(totals["tokens"]["cache_read_input_tokens"]["total"], 3)


if __name__ == "__main__":
    unittest.main()

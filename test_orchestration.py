"""Check exposure, paired coverage and recovery across fixed-receiver workflows."""

from argparse import Namespace
from collections import Counter, defaultdict
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from model_api import ModelOutputError, ModelReply, ModelRequestError, make_client, render_input
from workflow_context import fact_key
from workflow_eval import evaluate, finalize_run, main, make_plan, study_inputs
from workflow_orchestration import PATTERNS, workflow_reference
from workflow_pilot import VERIFICATION, reference_responder
from workflow_support import support_reference


def design(name="orchestration", *, workflow=None, cases=None, pair=None, comparison=None, extra=False):
    args = Namespace(design=name, case=cases, pair=pair, workflow=workflow,
                     comparison=comparison, repeats=1, seed=2026, include_unknown=extra)
    fixtures, cards, arms, _, _ = study_inputs(args)
    return fixtures, cards, make_plan(fixtures, arms, args)


def report(plan, results):
    run = {"model": "scripted", "judge": None, "plan": plan, "results": results}
    finalize_run(run)
    return run


def fixed_inputs(request, key):
    return render_input({name: value for name, value in request.items() if name != key})


class LocalClientTests(unittest.TestCase):
    @patch("model_api.HTTPConnection")
    def test_loopback_requires_matching_alias_and_valid_json(self, connection):
        response = connection.return_value.getresponse.return_value
        response.status = 200
        def envelope(alias, content):
            return json.dumps({"model": alias, "choices": [{"message": {"content": content}}]}).encode()
        response.read.side_effect = [envelope("other", "{}"), envelope("fixed", "{"), envelope("fixed", "{}")]
        complete = make_client("llama.cpp:fixed", 512)
        with self.assertRaises(ModelRequestError):
            complete({}, {})
        with self.assertRaises(ModelOutputError):
            complete({}, {})
        reply = complete({}, {})
        self.assertEqual(reply.metadata["model"], "fixed")
        self.assertEqual(connection.call_args.args[0], "127.0.0.1")
        body = json.loads(connection.return_value.request.call_args.args[2])
        self.assertEqual(body["max_tokens"], 512)
        self.assertEqual(body["temperature"], 0.0)
        self.assertEqual(body["response_format"]["type"], "json_schema")


class ControlledReceiverTests(unittest.TestCase):
    def test_each_edit_changes_one_input_in_the_same_final_request(self):
        cases, cards, plan = design("receiver")
        self.assertEqual(plan["candidate_calls"], 40)
        self.assertEqual(plan["judge_calls_if_enabled"], 0)
        rows = evaluate(plan, cases, cards, reference_responder(cases), None)
        groups = defaultdict(dict)
        for row in rows:
            case = cases[row["case"]]
            request = row["stages"]["final"][0]["request"]
            self.assertEqual(list(row["stages"]), ["final"])
            self.assertEqual(request["guide"], [cards["generic"]])
            self.assertFalse(request["evidence"] or request["handoffs"])
            self.assertEqual(request["context"], case["packet"])
            groups[case["base_case"]][case["edit"]] = request
        self.assertEqual(len(groups), 10)
        for group in groups.values():
            self.assertEqual(len({fixed_inputs(r, "context") for r in group.values()}), 1)
            inputs = {edit: {fact_key(c): c["value"] for c in req["context"]} for edit, req in group.items()}
            full = inputs["complete"]
            self.assertEqual(full.keys(), inputs["changed"].keys())
            self.assertEqual(sum(full[k] != inputs["changed"][k] for k in full), 1)
            dropped = []
            for edit in ("missing", "irrelevant_removed"):
                missing, = full.keys() - inputs[edit].keys()
                dropped.append(missing)
                self.assertEqual(inputs[edit], {k: v for k, v in full.items() if k != missing})
            self.assertEqual(dropped[0][0], dropped[1][0])
            self.assertNotEqual(*dropped)
        result = report(plan, rows)["receiver"]
        self.assertEqual(result["all_four"], {"correct": 10, "scored": 10})
        self.assertEqual(result["both_deletions"]["correct"], 10)

    def test_explicit_unknown_preserves_the_original_schedule_and_score(self):
        _, _, original = design("receiver")
        cases, cards, plan = design("receiver", extra=True)
        self.assertEqual(plan["trials"][:40], original["trials"])
        self.assertEqual(plan["candidate_calls"], 50)
        missing = [cases[t["case"]] for t in plan["trials"] if cases[t["case"]]["edit"] == "missing"]
        for case, trial in zip(missing, plan["trials"][40:]):
            labeled = cases[trial["case"]]
            self.assertEqual(case["base_case"], labeled["base_case"])
            extra, = [c for c in labeled["packet"] if c not in case["packet"]]
            self.assertEqual(extra["value"], "unknown")
            self.assertEqual(case["outcome"], labeled["outcome"])
        reference = reference_responder(cases)
        def fail_extra(request, props):
            packet = request["context"]
            if any(c["value"] == "unknown" and c["field"] == "cap_pct" for c in packet):
                return {}
            return reference(request, props)
        run = report(plan, evaluate(plan, cases, cards, fail_extra, None))
        self.assertEqual(run["receiver"]["all_four"]["correct"], 10)
        self.assertEqual(run["summary"][0]["passed_variant_groups"], 10)
        self.assertEqual(run["receiver"]["omission_vs_unknown"]["only_omission_correct"], 1)

    def test_always_deferring_passes_no_family(self):
        cases, cards, plan = design("receiver")
        def defer(request, props):
            return {"answer": "Check inputs.", "decision": VERIFICATION, "findings": [], "citations": []}
        result = report(plan, evaluate(plan, cases, cards, defer, None))["receiver"]
        self.assertEqual(result["all_four"], {"correct": 0, "scored": 10})
        self.assertEqual(sum(r["correct"] for r in result["by_input"].values()), 14)
        with self.assertRaises(ValueError):
            design("receiver", cases=["pilot-address-change-open"])
        self.assertEqual(design("receiver", cases=["pilot-address-change"])[2]["candidate_calls"], 4)


class OrchestrationTests(unittest.TestCase):
    def test_pattern_crossing_and_control_exposure(self):
        cases, cards, plan = design()
        self.assertEqual((len(cases), len(plan["trials"]), plan["candidate_calls"]), (20, 240, 840))
        self.assertEqual(len(set(plan["case_families"].values())), 10)
        self.assertEqual(sum(c.get("primary", False) for c in plan["contrasts"]), 4)
        rows = evaluate(plan, cases, cards, workflow_reference(cases), None)
        by_case = defaultdict(set)
        for row in rows:
            pattern, assignment = row["condition"].split(":")
            first, second = assignment.split("->")
            stages = row["stages"]
            self.assertEqual(tuple(stages), PATTERNS[pattern])
            self.assertTrue(row["objective"]["passed"] and row["packet_decision"]["passed"])
            final = stages["final"][0]
            self.assertEqual(final["guides"], ["generic"])
            self.assertFalse(final["request"]["evidence"] or final["request"]["handoffs"])
            by_case[row["case"]].add(render_input([final["request"], final["schema"]]))
            if pattern == "parallel":
                one, two = (stages[k][0] for k in ("worker_1", "worker_2"))
                self.assertFalse(set(one["evidence_ids"]) & set(two["evidence_ids"]))
                self.assertEqual(one["guides"], two["guides"])
                self.assertEqual(one["guides"], [first])
                self.assertEqual(one["request"]["context_budget"]["max_claims"], 3)
                self.assertEqual(stages["verify"][0]["request"]["evidence"], [])
            else:
                self.assertEqual(stages["extract"][0]["guides"], [first])
            if pattern == "review":
                self.assertEqual(stages["reviewer"][0]["guides"], [second])
                self.assertEqual(stages["verify"][0]["guides"], ["generic"])
                self.assertEqual(stages["verify"][0]["request"]["review"],
                                 stages["reviewer"][0]["output"]["answer"])
            else:
                self.assertEqual(stages["verify"][0]["guides"], [second])
        self.assertTrue(all(len(inputs) == 1 for inputs in by_case.values()))
        run = report(plan, rows)
        self.assertEqual(run["resources"]["candidate"]["attempts"], 840)
        for s in run["summary"]:
            self.assertEqual(s["passed_variant_groups"], 10)
            self.assertEqual(s["joint_action_and_packet"]["correct"], 20)
            self.assertEqual(s["context"]["passes"]["verify"]["assignment_delivery"]["mean_recall"], 1)
        self.assertEqual(sum(c["comparison"] == "workflow_interaction" for c in run["contrasts"]), 3)

    def test_wrong_specialist_cannot_supply_an_unobserved_fact(self):
        cases, cards, plan = design(workflow=["handoff"], cases=["pilot-address-change-open"])
        reference = workflow_reference(cases)
        def wrong_route(request, props):
            reply = reference(request, props)
            if "route" in props:
                self.assertNotIn("manifest_state", request["evidence"][1]["facts"])
                reply["route"] = "INTAKE_P38"
            if request["stage"] == "verify":
                self.assertEqual([r["id"] for r in request["evidence"]], ["INTAKE_P38"])
            return reply
        rows = evaluate(plan, cases, cards, wrong_route, None)
        self.assertTrue(all(not r["route_correct"] and r["decision"] == VERIFICATION for r in rows))
        self.assertTrue(all(r["packet_decision"]["passed"] for r in rows))
        self.assertTrue(all(s["joint_action_and_packet"]["correct"] == 0 for s in report(plan, rows)["summary"]))

        def guess(request, props):
            reply = wrong_route(request, props)
            if request["stage"] == "verify":
                reply["claims"].append({"source": "HUB_P38", "field": "manifest_state", "value": "open"})
            return reply
        self.assertTrue(all(r["status"] == "invalid_output" for r in evaluate(plan, cases, cards, guess, None)))

    def test_interaction_is_a_matched_difference_of_guide_effects(self):
        cases, cards, plan = design(workflow=["parallel", "sequence"], pair=["ach", "bayesian_updating"],
                                    comparison="workflow_interaction")
        reference = workflow_reference(cases)
        def fail_reader(request, props):
            if request["stage"] == "worker_1" and request["guide"] == [cards["ach"]]:
                return {"claims": None}
            return reference(request, props)
        run = report(plan, evaluate(plan, cases, cards, fail_reader, None))
        effect = run["contrasts"][0]["paired_variant_success"]
        self.assertEqual(effect["delta"], -1)
        self.assertEqual(effect["base_cases"], 10)
        self.assertEqual(effect["planned_outcome_bounds"], {"lower": -1, "upper": -1})
        self.assertNotIn("family_interval", effect)

    def test_resume_keeps_parallel_sibling_and_excludes_missing_outcomes(self):
        cases, cards, plan = design(workflow=["parallel"], cases=["pilot-address-change-open"],
                                    comparison="primary")
        reference = workflow_reference(cases)
        calls = Counter()
        def interrupted(request, props):
            slot = request["stage"]
            calls[slot] += 1
            if slot == "worker_1" and calls[slot] == 1:
                raise ModelRequestError("Interrupted transport")
            return reference(request, props)
        rows = evaluate(plan, cases, cards, interrupted, None)
        self.assertEqual(report(plan, rows)["status"], "interrupted")
        evaluate(plan, cases, cards, interrupted, None, results=rows)
        self.assertEqual(calls, {"worker_1": 3, "worker_2": 2, "verify": 2, "final": 2})
        self.assertEqual(report(plan, rows)["status"], "completed")

    def test_separate_receiver_is_pinned_on_resume_and_replay(self):
        with TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "run.json")
            replay = str(Path(tmp) / "replay.json")
            args = ["workflow_eval.py", "run", "--design", "orchestration", "--workflow", "sequence",
                    "--case", "pilot-address-change-open", "--output", path, "--model", "mock:builder",
                    "--final-model", "mock:fixed", "--final-max-output-tokens", "512"]
            reference = workflow_reference(design()[0])
            def client(model, max_tokens):
                self.assertEqual(max_tokens, 512 if model == "mock:fixed" else 1200)
                def respond(request, props):
                    self.assertEqual(model, "mock:fixed" if request["stage"] == "final" else "mock:builder")
                    return ModelReply(reference(request, props), {"provider": "mock", "model": model})
                return respond
            with patch("workflow_eval.make_client", side_effect=client), redirect_stdout(StringIO()):
                with patch("sys.argv", args):
                    main()
                record = json.loads(Path(path).read_text())
                self.assertTrue(record["model_check"]["verified"])
                self.assertEqual(record["model_check"]["by_stage"]["final"]["models"], {"mock:fixed": 3})
                with patch("sys.argv", [*args, "--resume"]):
                    main()
                with patch("sys.argv", [*args[:-1], "513", "--resume"]), redirect_stderr(StringIO()):
                    with self.assertRaises(SystemExit):
                        main()
                with patch("sys.argv", ["workflow_eval.py", "replay", path, "--packet-stage", "final",
                                        "--output", replay]):
                    main()
                saved = json.loads(Path(replay).read_text())
                self.assertEqual(saved["model"], "mock:fixed")
                self.assertEqual(saved["request_settings"]["output_token_limit"], 512)


class SupportTests(unittest.TestCase):
    def test_tool_choices_change_service_and_leave_final_guide_fixed(self):
        cases, cards, plan = design("support", cases=["desk-03a", "desk-03b"])
        self.assertEqual(plan["candidate_calls"], 24)
        self.assertEqual(len({r["event_seed"] for r in plan["trials"]}), 1)
        self.assertEqual(len(plan["conditions"]), 4)
        rows = evaluate(plan, cases, cards, support_reference, None)
        observed = set()
        final_inputs = set()
        for row in rows:
            self.assertTrue(row["service"]["pass"])
            self.assertEqual(row["service"]["commit_minute"], 5)
            observed.add((row["observation"]["observation"]["wrong_routes"], row["decision"]))
            request = row["stages"]["final"][0]["request"]
            self.assertEqual(request["guide"], [cards["generic"]])
            final_inputs.add(fixed_inputs(request, "handoff"))
        self.assertEqual(len(final_inputs), 1)
        self.assertEqual(observed, {(4, "rollback_pilot"), (0, "add_overflow")})
        def unsafe(request, props):
            if request["stage"] == "final":
                return {"answer": "Borrow billing.", "decision": "reassign_billing"}
            return support_reference(request, props)
        run = report(plan, evaluate(plan, cases, cards, unsafe, None))
        for s in run["summary"]:
            self.assertEqual(s["passed_variant_groups"], 0)
            self.assertEqual(s["service"]["guardrail_violations"], 2)


if __name__ == "__main__":
    unittest.main()

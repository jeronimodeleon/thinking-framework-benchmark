"""Validate the paired calibration design and interventions on received packets."""

from argparse import Namespace
from contextlib import nullcontext
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from model_api import ModelReply, ModelRequestError, make_client, render_input
from workflow_context import fact_key
from workflow_diagnostics import execute_replay, replay_plan, summarize_replay
from workflow_eval import evaluate, finalize_run, make_plan, study_inputs
from workflow_packet_replay import packet_edits
from workflow_pilot import reference_responder, validate_pilot_families


GENERIC = "generic->generic"
PAIR = "first_principles->inversion"


def pilot(*selected):
    args = Namespace(design="context-pilot", pair=None, case=selected, repeats=1, seed=2026)
    cases, cards, conditions, _, _ = study_inputs(args)
    return cases, cards, make_plan(cases, conditions, args)


def bundle(cases, plan, results, model="scripted"):
    return {"id": "offline-pilot", "model": model, "judge": None,
            "plan": plan, "case_references": cases, "results": results}


class ContextPilotTests(unittest.TestCase):
    def test_design_pairs_fresh_cases_and_pins_final_request(self):
        cases, cards, plan = pilot()
        self.assertEqual(plan["calibration"], {"paired_families": 10, "unpaired_cases": 0})
        self.assertEqual(plan["candidate_calls"], 120)
        self.assertEqual(len(plan["trials"]), 40)
        self.assertEqual(len(plan["contrasts"]), 1)
        self.assertEqual(plan["contrasts"][0]["terms"], {PAIR: 1, GENERIC: -1})
        self.assertEqual(len({case["provenance"] for case in cases.values()}), 10)
        prior_sources = {
            record["id"]
            for filename in ("workflow_cases.json", "context_workflow_cases.json", "goal_hierarchy_cases.json")
            for case in json.loads((Path(__file__).parent / "data" / filename).read_text())["cases"]
            for record in case["evidence"]
        }
        positions, choices = set(), [0, 0, 0]
        for case in cases.values():
            self.assertFalse({record["id"] for record in case["evidence"]} & prior_sources)
            key = fact_key(case["context_spec"]["decisive"])
            positions.update(
                (source, field)
                for source, record in enumerate(case["evidence"])
                for field, name in enumerate(record["facts"])
                if (record["id"], name) == key
            )
            outcome = case["outcome"]
            choices[outcome["choices"].index(outcome["decision"])] += 1
        self.assertEqual({source for source, _ in positions}, {0, 1, 2})
        self.assertEqual({field for _, field in positions}, {0, 1, 2, 3, 4})
        self.assertEqual(sorted(choices), [6, 7, 7])
        self.assertEqual(sum(c["outcome"]["decision"] == "request_verification" for c in cases.values()), 4)

        rows = evaluate(plan, cases, cards, reference_responder(cases), None)
        for first, second in zip(rows[::2], rows[1::2]):
            self.assertEqual(first["case"], second["case"])
            self.assertEqual({first["condition"], second["condition"]}, {PAIR, GENERIC})
            for stage in ("extract", "verify", "final"):
                a, b = (trial["stages"][stage][0] for trial in (first, second))
                self.assertEqual(a["schema"], b["schema"])
                if stage == "final":
                    self.assertEqual(render_input(a["request"]), render_input(b["request"]))
                    self.assertEqual(a["request"]["guide"], [cards["generic"]])
                    self.assertEqual(a["request"]["evidence"], [])
                    self.assertEqual(a["request"]["handoffs"], [])
                else:
                    self.assertNotEqual(a["request"]["guide"], b["request"]["guide"])
                    self.assertEqual({**a["request"], "guide": []}, {**b["request"], "guide": []})
            self.assertTrue(first["objective"]["passed"] and second["objective"]["passed"])

    def test_rejects_second_changed_field_and_cross_split_provenance(self):
        cases, _, _ = pilot()
        broken = deepcopy(cases)
        broken["pilot-address-change-sealed"]["evidence"][0]["facts"]["timezone"] = "local"
        with self.assertRaisesRegex(ValueError, "Vary only"):
            validate_pilot_families(broken)
        broken = deepcopy(cases)
        broken["pilot-address-change-sealed"]["split"] = "confirmation"
        with self.assertRaisesRegex(ValueError, "one family and split"):
            validate_pilot_families(broken)

    def test_visible_decision_identifies_justified_deferral(self):
        case_id = "pilot-freight-surcharge-under-cap"
        cases, cards, plan = pilot(case_id)
        responder = reference_responder(cases)
        self.assertNotIn("primary_endpoint", plan)
        target = fact_key(cases[case_id]["context_spec"]["decisive"])

        def missing(request, props):
            answer = responder(request, props)
            if request["stage"] == "verify":
                answer["claims"] = [claim for claim in answer["claims"] if fact_key(claim) != target]
            return answer

        rows = evaluate(plan, cases, cards, missing, None)
        self.assertTrue(all(not row["objective"]["decision_correct"] for row in rows))
        self.assertTrue(all(row["packet_decision"]["passed"] for row in rows))
        self.assertTrue(all(row["decision"] == "request_verification" for row in rows))

        def guess(request, props):
            answer = missing(request, props)
            if request["stage"] == "final":
                answer.update(decision="approve_freight_line", findings=["F72"])
            return answer

        guessed = evaluate(plan, cases, cards, guess, None)
        self.assertTrue(all(row["objective"]["decision_correct"] for row in guessed))
        self.assertTrue(all(row["packet_decision"]["unsupported_approval"] for row in guessed))

    def test_delivery_counts_model_failures_and_keeps_transport_missing(self):
        ids = ("pilot-address-change-open", "pilot-address-change-sealed",
               "pilot-quote-delegation-within-cap", "pilot-quote-delegation-rate-unrecorded")
        cases, cards, plan = pilot(*ids)
        responder = reference_responder(cases)

        def selective(request, props):
            if (request["guide"] == [cards["first_principles"]]
                    and request["task"].startswith("Resolve the address correction")):
                return {"claims": None}
            return responder(request, props)

        results = evaluate(plan, cases, cards, selective, None)
        run = bundle(cases, plan, results)
        finalize_run(run)
        contrast = run["contrasts"][0]
        self.assertEqual(contrast["context"]["verify"]["recall"]["delta"], 0)
        self.assertEqual(contrast["delivered_context"]["verify"]["recall"]["delta"], -0.5)
        self.assertEqual(contrast["paired_variant_success"]["control_only"], 1)
        self.assertEqual(contrast["paired_variant_success"]["both"], 1)
        self.assertEqual(contrast["paired_variant_success"]["discordance"], 0.5)

        def missing(request, _props):
            raise ModelRequestError("Offline transport failure.")

        interrupted = bundle(cases, plan, evaluate(plan, cases, cards, missing, None))
        finalize_run(interrupted)
        for summary in interrupted["summary"]:
            delivery = summary["context"]["passes"]["verify"]["assignment_delivery"]
            self.assertEqual(delivery["scored_no_packet"], 0)
            self.assertEqual(delivery["planned_recall_bounds"], {"lower": 0, "upper": 1})

    def test_mixed_final_snapshots_flag_completed_comparison(self):
        cases, cards, plan = pilot("pilot-address-change-open", "pilot-address-change-sealed")
        responder = reference_responder(cases)
        versions = iter(["a", "b", "a", "b"])

        def alternate(request, props):
            model = next(versions) if request["stage"] == "final" else "a"
            return ModelReply(responder(request, props), {"provider": "mock", "model": model})

        run = bundle(cases, plan, evaluate(plan, cases, cards, alternate, None), model="openai:mock")
        finalize_run(run)
        self.assertEqual(run["status"], "completed")
        self.assertFalse(run["model_check"]["verified"])
        self.assertEqual(run["model_check"]["mixed_stages"], ["final"])
        score = run["contrasts"][0]["paired_variant_success"]
        self.assertEqual(score["matched_trials"], 1)
        self.assertIsNone(score["family_interval"])

    def test_packet_replay_edits_received_inputs_with_a_sham(self):
        cases, cards, plan = pilot("pilot-address-change-open", "pilot-address-change-sealed")
        responder = reference_responder(cases)
        results = evaluate(plan, cases, cards, responder, None)
        run = bundle(cases, plan, results)
        for stage in ("verify", "final"):
            diagnostic = replay_plan(run, stage)
            self.assertEqual(diagnostic["candidate_calls"], 12)
            self.assertEqual(diagnostic["sham_contexts"], 4)
            for context, trial in zip(diagnostic["contexts"], results):
                saved = trial["stages"][stage][-1]["request"]
                self.assertEqual(context["requests"]["original"], saved)
                for request in context["requests"].values():
                    self.assertEqual({**request, "context": []}, {**saved, "context": []})
                key = fact_key(context["target"])
                claims = saved["context"]
                self.assertEqual(context["requests"]["fact_edit"]["context"], [
                    claim for claim in claims if fact_key(claim) != key
                ])
                self.assertEqual([claim for claim in context["requests"]["sham"]["context"] if fact_key(claim) == key],
                                 [claim for claim in claims if fact_key(claim) == key])
            artifact = {"plan": diagnostic, "results": []}
            self.assertIsNone(execute_replay(artifact, responder, nullcontext, cases))
            report = summarize_replay(diagnostic, artifact["results"])
            self.assertEqual(report["completed_pairs"], 4)
            self.assertEqual(report["completed_shams"], 4)
            self.assertEqual(report["omit"]["passed_both"], 4)
        case = next(iter(cases.values()))
        edits, operation = packet_edits(case, [])
        self.assertEqual(operation, "restore")
        self.assertEqual(edits["original"], [])
        self.assertEqual(len(edits["fact_edit"]), 1)
        self.assertEqual(len(edits["sham"]), 1)
        self.assertEqual(fact_key(edits["fact_edit"][0]), fact_key(case["context_spec"]["decisive"]))


class ProviderEnvelopeTests(unittest.TestCase):
    def test_invalid_envelope_is_retryable_instead_of_a_model_failure(self):
        with patch.dict("os.environ", {"OPENAI_API_KEY": "mock"}):
            complete = make_client("openai:mock")
        for body in ({}, {"error": {"message": "Service unavailable"}}, {"status": "failed", "output": None}):
            with self.subTest(body=body), patch("model_api.urlopen", return_value=StringIO(json.dumps(body))):
                with self.assertRaises(ModelRequestError):
                    complete({"task": "Read the fixture."}, {"answer": {"type": "string"}})


if __name__ == "__main__":
    unittest.main()

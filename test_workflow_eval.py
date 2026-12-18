"""Regression tests for fixture outcomes, paired estimators, and trial accounting."""

from argparse import Namespace
from contextlib import redirect_stderr
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from model_api import ModelRequestError
from workflow_analysis import matched_effect, summarize_trials
from workflow_eval import evaluate, main, make_plan, run_case, scripted_reply, study_inputs


def fixture_plan(design="focal", case=None, *, split="development", comparison=None):
    args = Namespace(design=design, pair=None, case=case, repeats=1, seed=2026, split=split,
                     comparison=comparison)
    cases, cards, conditions, _, _ = study_inputs(args)
    return cases, cards, make_plan(cases, conditions, args)


class WorkflowOutcomeTests(unittest.TestCase):
    def setUp(self):
        self.cases, self.cards, plan = fixture_plan()
        self.condition = plan["conditions"][0]

    def supplier_result(self, case_id, route, decision, citations):
        def complete(request, properties):
            if "route" in properties:
                return {"route": route, "answer": "Verify the controlling requirement."}
            return {"answer": decision, "decision": decision, "citations": citations}

        return run_case(self.cases[case_id], self.condition, self.cards, complete)

    def test_certificate_counterfactual_flips_decision(self):
        expired = self.supplier_result("supplier-certificate", "documentation", "hold", ["S2"])
        current = self.supplier_result("supplier-certificate-current", "documentation", "approve", ["S2"])
        stale_action = self.supplier_result("supplier-certificate-current", "documentation", "hold", ["S2"])
        self.assertTrue(expired["objective"]["passed"])
        self.assertTrue(current["objective"]["passed"])
        self.assertFalse(stale_action["objective"]["decision_correct"])
        self.assertFalse(stale_action["objective"]["passed"])

    def test_unobserved_certificate_fails_provenance_check(self):
        result = self.supplier_result("supplier-certificate", "logistics", "hold", ["S2"])
        self.assertTrue(result["objective"]["decision_correct"])
        self.assertFalse(result["route_correct"])
        self.assertFalse(result["objective"]["citations_accessible"])
        self.assertFalse(result["objective"]["passed"])

    def test_invalid_completion_counts_as_objective_failure(self):
        cases, cards, plan = fixture_plan("quick", ["investment-screen"])
        results = evaluate(plan, cases, cards, lambda *_: {"answer": ""}, None)
        summaries, _, contrasts = summarize_trials(plan, results)
        self.assertTrue(all(row["status"] == "invalid_output" for row in results))
        self.assertEqual(summaries[0]["objective_trials"], 1)
        self.assertEqual(summaries[0]["objective_passed"], 0)
        self.assertEqual(contrasts[0]["objective_success"]["matched_trials"], 1)
        self.assertEqual(contrasts[0]["judge_score"]["matched_trials"], 0)


class ResearchSynthesisTests(unittest.TestCase):
    def setUp(self):
        self.cases, self.cards, plan = fixture_plan(split="research")
        self.condition = plan["conditions"][0]

    def research_result(self, case_id, decision, findings):
        def complete(request, properties):
            if "findings" in properties:
                return {"answer": decision, "decision": decision,
                        "citations": ["R1", "R2"], "findings": findings}
            return scripted_reply(request, properties)

        return run_case(self.cases[case_id], self.condition, self.cards, complete)

    def test_replication_threshold_changes_shortlist_and_decision(self):
        first = self.cases["triage-replication-at-threshold"]
        contrast = self.cases["triage-replication-below-threshold"]
        self.assertEqual(first["task"], contrast["task"])
        self.assertEqual(first["evidence"][0], contrast["evidence"][0])
        self.assertEqual(first["evidence"][1]["text"].replace("T12: +5", "T12: +4"),
                         contrast["evidence"][1]["text"])
        at = self.research_result("triage-replication-at-threshold", "expand", ["T11", "T12"])
        below = self.research_result("triage-replication-below-threshold", "continue_pilot", ["T11"])
        stale = self.research_result("triage-replication-below-threshold", "expand", ["T11", "T12"])
        self.assertTrue(at["objective"]["passed"])
        self.assertTrue(below["objective"]["passed"])
        self.assertFalse(stale["objective"]["decision_correct"])
        self.assertEqual(stale["finding_scores"]["extra_ids"], ["T12"])

    def test_precision_and_recall_identify_different_errors(self):
        case = "triage-replication-at-threshold"
        missed = self.research_result(case, "expand", ["T11"])
        extra = self.research_result(case, "expand", ["T11", "T12", "T13", "T13"])
        self.assertEqual(missed["finding_scores"]["precision"], 1.0)
        self.assertEqual(missed["finding_scores"]["recall"], 0.5)
        self.assertEqual(missed["finding_scores"]["missing_ids"], ["T12"])
        self.assertEqual(extra["finding_scores"]["precision"], 2 / 3)
        self.assertEqual(extra["finding_scores"]["recall"], 1.0)
        self.assertEqual(extra["finding_scores"]["extra_ids"], ["T13"])
        self.assertFalse(missed["objective"]["passed"])
        self.assertFalse(extra["objective"]["passed"])


class WorkflowAnalysisTests(unittest.TestCase):
    def test_screen_reports_every_scheduled_pair(self):
        cases, cards, plan = fixture_plan("screen")
        results = evaluate(plan, cases, cards, scripted_reply, scripted_reply)
        _, _, contrasts = summarize_trials(plan, results)
        assignments = [row for row in contrasts if row["comparison"] == "stage_assignment"]
        interactions = [row for row in contrasts if row["comparison"] == "interaction"]
        self.assertEqual(len(assignments), 12)
        self.assertEqual(len(interactions), 24)
        self.assertTrue(all(row["judge_score"]["base_cases"] == 4 for row in assignments))

    def test_comparison_selection_executes_only_its_required_arms(self):
        cases, cards, plan = fixture_plan(split="research", comparison="stage_assignment")
        calls = []

        def complete(request, properties):
            calls.append(request["stage"])
            return scripted_reply(request, properties)

        results = evaluate(plan, cases, cards, complete, None)
        _, _, contrasts = summarize_trials(plan, results)
        self.assertEqual(len(results), 4)
        self.assertEqual(plan["candidate_calls"], 12)
        self.assertEqual(len(calls), plan["candidate_calls"])
        self.assertEqual(len(contrasts), 1)
        self.assertEqual(contrasts[0]["objective_success"]["matched_trials"], 2)
        self.assertEqual(contrasts[0]["objective_success"]["base_cases"], 1)

    def test_unavailable_comparison_fails_during_planning(self):
        with self.assertRaisesRegex(ValueError, "Comparison 'display_order' is unavailable"):
            fixture_plan("quick", comparison="display_order")

    def test_family_weights_are_independent_of_variant_and_repeat_counts(self):
        left = {("variant-a", 1): 1, ("variant-a", 2): 1, ("variant-b", 1): 0,
                ("vendor", 1): 0, ("vendor", 2): 0}
        right = dict.fromkeys([*left, ("variant-b", 2)], 0)
        effect = matched_effect(
            {"left": 1, "right": -1}, {"left": left, "right": right},
            {"variant-a": "supplier", "variant-b": "supplier", "vendor": "vendor"}, 2,
        )
        self.assertEqual(effect["by_base_case"], {"supplier": 0.5, "vendor": 0})
        self.assertEqual(effect["delta"], 0.25)
        self.assertEqual(effect["matched_trials"], 5)
        self.assertEqual(effect["planned_trials"], 6)

    def test_provider_error_preserves_preceding_results(self):
        calls = 0

        def complete(request, properties):
            nonlocal calls
            calls += 1
            if calls == 3:
                raise ModelRequestError("Simulated transport failure.")
            return scripted_reply(request, properties)

        with TemporaryDirectory() as directory:
            output = Path(directory) / "run.json"
            argv = ["workflow_eval.py", "run", "--case", "supplier-certificate", "--model",
                    "openai:unittest", "--output", str(output)]
            with (patch("sys.argv", argv), patch("workflow_eval.make_client", return_value=complete),
                  redirect_stderr(StringIO()), self.assertRaises(SystemExit) as exit_status):
                main()
            result = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(exit_status.exception.code, 2)
        self.assertEqual(result["status"], "interrupted")
        self.assertEqual([trial["status"] for trial in result["results"]], ["completed", "request_error"])
        self.assertEqual(len(result["plan"]["trials"]), 7)

    def test_judge_request_error_retains_candidate_result(self):
        cases, cards, plan = fixture_plan("quick", ["supplier-certificate-current"])

        def judge(*_):
            raise ModelRequestError("Simulated judge transport failure.")

        results = evaluate(plan, cases, cards, scripted_reply, judge)
        self.assertEqual(len(results), len(plan["trials"]))
        self.assertTrue(all(row["status"] == "completed" for row in results))
        self.assertEqual(results[0]["status"], "completed")
        self.assertIn("answer", results[0])
        self.assertIn("objective", results[0])
        self.assertIn("judge_request_error", results[0])
        self.assertNotIn("grade", results[0])


if __name__ == "__main__":
    unittest.main()

"""Verify context transfer, matched sequence contrasts, and controlled replay."""

from argparse import Namespace
from contextlib import nullcontext
import json
import re
import unittest

from model_api import ModelOutputError, ModelRequestError
from workflow_analysis import summarize_trials
from workflow_context import CONTEXT_PASSES, decode_context, fact_key, reference_claims
from workflow_diagnostics import execute_replay, replay_plan, summarize_replay
from workflow_eval import evaluate, make_plan, run_case, scripted_reply, study_inputs


TRIAGE_PAIR = ("context-triage-at-threshold", "context-triage-below-threshold")
REFUND_CASE = "context-refund-within-window"


def context_plan(case=None, comparison=None, pair=None):
    args = Namespace(design="context", pair=pair, case=case, repeats=1, seed=2026, comparison=comparison)
    cases, cards, conditions, _, _ = study_inputs(args)
    return cases, cards, make_plan(cases, conditions, args)


def scripted_triage_decision(request, _properties):
    claims = {fact_key(claim): claim["value"] for claim in request["context"]}
    findings = ["T11"] if ("R1", "T11.initial") in claims and ("R2", "T11.replication") in claims else []
    if ("R1", "T12.initial") in claims and ("R2", "T12.replication") in claims:
        gain = int(re.search(r"gain (\d+) percentage points", claims["R2", "T12.replication"])[1])
        if gain >= 5:
            findings.append("T12")
    return {"answer": "Applied the verified trial criteria.", "citations": ["R1", "R2"],
            "decision": "expand" if len(findings) >= 2 else "continue_pilot", "findings": findings}


def rollout_with_selective_handoffs(cases, cards):
    required = {fact_key(claim) for claim in reference_claims(cases[TRIAGE_PAIR[0]])}
    initial, replication = ("R1", "T12.initial"), ("R2", "T12.replication")

    def complete(request, properties):
        if request["stage"] == "final":
            return scripted_triage_decision(request, properties)
        if request["stage"] == "extract":
            selected = required - {replication}
            if request["guide"] != [cards["first_principles"]]:
                selected = selected - {initial}
        else:
            selected = {fact_key(claim) for claim in request["context"]}
            if initial in selected and request["guide"] == [cards["inversion"]]:
                selected.add(replication)
        return {"claims": [
            {"source": record["id"], "field": field, "value": value}
            for record in request["evidence"] for field, value in record["facts"].items()
            if (record["id"], field) in selected
        ]}

    return complete


class ContextWorkflowTests(unittest.TestCase):
    def test_plan_crosses_ordered_guides_under_one_final_configuration(self):
        cases, _, plan = context_plan(pair=["bayesian_updating", "reversibility"])
        self.assertEqual(plan["split"], "context")
        self.assertEqual(len(plan["conditions"]), 7)
        self.assertEqual(len(set(plan["case_families"].values())), 3)
        self.assertEqual(len(plan["trials"]), 42)
        self.assertEqual(plan["candidate_calls"], 126)
        self.assertEqual(plan["context_study"]["final_guide"], "generic")
        self.assertEqual(plan["primary_endpoint"], "paired_variant_success")
        primary = next(row for row in plan["contrasts"] if row.get("primary"))
        self.assertEqual(primary["terms"], {"bayesian_updating->reversibility": 1, "generic->generic": -1})
        arms = {row["id"] for row in plan["conditions"]}
        for offset in range(0, len(plan["trials"]), 7):
            block = plan["trials"][offset:offset + 7]
            self.assertEqual(len({row["case"] for row in block}), 1)
            self.assertEqual({row["condition"] for row in block}, arms)
        self.assertTrue(all(case["workflow"] == "context" for case in cases.values()))

    def test_final_request_uses_only_verified_packet_and_fixed_generic_guide(self):
        cases, cards, plan = context_plan([REFUND_CASE], comparison="stage_assignment")
        case = cases[REFUND_CASE]
        full = reference_claims(case)
        final_claims = [claim for claim in full if claim["source"] == "REFUND_RULE"]

        def complete(request, properties):
            if request["stage"] == "extract":
                return {"claims": full[::-1]}
            if request["stage"] == "verify":
                self.assertEqual(request["context"], full)
                self.assertEqual(request["evidence"], case["evidence"])
                return {"claims": final_claims}
            return {"answer": "Refund the settled order.", "decision": "refund_now",
                    "citations": ["REFUND_RULE", "ORDER_C17"]}

        results = evaluate(plan, cases, cards, complete, None)
        finals = [row["stages"]["final"][0] for row in results]
        self.assertEqual(len(finals), 2)
        self.assertEqual(finals[0]["schema"], finals[1]["schema"])
        self.assertEqual(finals[0]["request"], finals[1]["request"])
        final = finals[0]["request"]
        self.assertEqual(final["guide"], [cards["generic"]])
        self.assertEqual(final["context"], final_claims)
        self.assertEqual(final["evidence"], [])
        self.assertEqual(final["handoffs"], [])
        self.assertNotIn("context_spec", final)
        for row in results:
            self.assertTrue(row["objective"]["decision_correct"])
            self.assertFalse(row["objective"]["citations_accessible"])
        summary, _, _ = summarize_trials(plan, results)
        self.assertEqual(summary[0]["context"]["fact_transitions"],
                         {"matched": 1, "retained": 3, "gained": 0, "lost": 2})

    def test_scores_distinguish_omission_wrong_source_and_conflicting_values(self):
        cases, _, _ = context_plan([REFUND_CASE])
        case = cases[REFUND_CASE]
        claims = [
            {"source": "REFUND_RULE", "field": "direct_refund_window", "value": "through day 30 after delivery, inclusive"},
            {"source": "ORDER_C17", "field": "current_elapsed_calendar_days", "value": "30"},
            {"source": "ORDER_C17", "field": "current_elapsed_calendar_days", "value": "31"},
            {"source": "REFUND_RULE", "field": "current_settlement", "value": "settled"},
            {"source": "ORDER_C17", "field": "current_settlement", "value": "cancelled"},
        ]
        score = decode_context(case, {"claims": claims + [claims[0]]})["context_score"]
        statuses = {item["field"]: item["status"] for item in score["facts"]}
        self.assertEqual(statuses, {"current_elapsed_calendar_days": "conflicting", "current_settlement": "wrong",
                                    "direct_refund_window": "correct", "outside_window": "missing",
                                    "settlement_requirement": "missing"})
        self.assertEqual(score["recall"], 0.2)
        self.assertEqual(score["precision"], 0.2)
        self.assertFalse(score["decisive_fact_correct"])
        self.assertFalse(score["passed"])
        self.assertEqual(len(score["unsupported_claims"]), 3)
        with self.assertRaises(ModelOutputError):
            decode_context(case, {"claims": claims + claims})
        with self.assertRaises(ModelOutputError):
            decode_context(case, {"claims": [{**claims[0], "value": "a" * 4096}]})

    def test_comparison_connects_completed_handoffs_to_exact_decision_lift(self):
        cases, cards, plan = context_plan(TRIAGE_PAIR)
        results = evaluate(plan, cases, cards, rollout_with_selective_handoffs(cases, cards), None)
        summary, _, contrasts = summarize_trials(plan, results)
        treated = next(row for row in summary if row["condition"] == "first_principles->inversion")
        self.assertEqual(treated["context"]["passes"]["extract"]["decisive_fact_correct"], 0)
        self.assertEqual(treated["context"]["passes"]["verify"]["decisive_fact_correct"], 2)
        self.assertEqual(treated["context"]["passes"]["verify"]["delivered"], 2)
        self.assertEqual(treated["context"]["fact_transitions"], {"matched": 2, "retained": 10, "gained": 2, "lost": 0})
        self.assertEqual(treated["context"]["final_action_by_context"]["complete"]["correct"], 2)
        primary = next(row for row in contrasts if row.get("primary"))
        self.assertEqual(primary["context"]["verify"]["decisive_fact_correct"]["delta"], 1)
        self.assertEqual(primary["final_action_success"]["delta"], 0.5)
        self.assertEqual(primary["paired_variant_success"]["delta"], 1)
        self.assertEqual(primary["paired_variant_success"]["planned_outcome_bounds"], {"lower": 1, "upper": 1})

        unavailable = [
            row for row in results
            if (row["condition"], row["case"]) != ("first_principles->inversion", TRIAGE_PAIR[0])
        ]
        _, _, contrasts = summarize_trials(plan, unavailable)
        incomplete = next(row for row in contrasts if row.get("primary"))
        self.assertEqual(incomplete["context"]["verify"]["recall"]["matched_trials"], 1)
        self.assertIsNone(incomplete["paired_variant_success"]["delta"])
        self.assertEqual(incomplete["paired_variant_success"]["planned_outcome_bounds"], {"lower": 0, "upper": 1})

    def test_context_replay_removes_only_decisive_claim_and_checks_warranted_changes(self):
        cases, cards, plan = context_plan(TRIAGE_PAIR, comparison="stage_assignment")
        results = evaluate(plan, cases, cards, rollout_with_selective_handoffs(cases, cards), None)
        run = {"id": "context-replay", "plan": plan, "results": results, "case_references": cases}
        diagnostic = replay_plan(run)
        self.assertEqual(diagnostic["candidate_calls"], 8)
        self.assertEqual(diagnostic["exclusions"], [])
        originals = {(row["case"], row["condition"]): row["stages"]["final"][0]["request"] for row in results}
        for context in diagnostic["contexts"]:
            present, omitted = (context["requests"][name] for name in ("present", "omitted"))
            target = fact_key(cases[context["case"]]["context_spec"]["decisive"])
            self.assertEqual(omitted, {
                **present, "context": [claim for claim in present["context"] if fact_key(claim) != target],
            })
            original = originals[context["case"], context["condition"]]
            self.assertEqual(present, {**original, "context": reference_claims(cases[context["case"]])})
        artifact = {"plan": diagnostic, "results": []}
        self.assertIsNone(execute_replay(artifact, scripted_triage_decision, nullcontext))
        self.assertEqual(summarize_replay(diagnostic, artifact["results"])["by_expected_decision_behavior"], {
            "change": {"planned": 2, "completed": 2, "passed": 2},
            "stable": {"planned": 2, "completed": 2, "passed": 2},
        })

    def test_resume_keeps_the_sent_packet_after_verifier_transport_failure(self):
        cases, cards, plan = context_plan([TRIAGE_PAIR[0]], comparison="stage_assignment")
        calls = []

        def interrupted(request, properties):
            calls.append(request)
            if request["stage"] == "verify":
                raise ModelRequestError("Verification request interrupted.")
            return scripted_reply(request, properties)

        partial = evaluate(plan, cases, cards, interrupted, None)
        self.assertEqual([request["stage"] for request in calls], list(CONTEXT_PASSES))
        stopped = json.loads(json.dumps(partial))
        condition = next(row for row in plan["conditions"] if row["id"] == stopped[0]["condition"])

        def resume(request, properties):
            calls.append(request)
            return scripted_reply(request, properties)

        result = run_case(cases[TRIAGE_PAIR[0]], condition, cards, resume, stages=stopped[0]["stages"])
        self.assertEqual(result["status"], "completed")
        self.assertEqual([request["stage"] for request in calls], [*CONTEXT_PASSES, "verify", "final"])
        self.assertEqual(calls[1], calls[2])
        self.assertEqual(partial[0]["stages"]["extract"], result["stages"]["extract"])


if __name__ == "__main__":
    unittest.main()

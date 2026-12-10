"""Verify the assigned goal layouts, paired fixture scores, and recovery."""

from argparse import Namespace
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from model_api import ModelRequestError
from workflow_analysis import summarize_trials
from workflow_diagnostics import handoff_packet
from workflow_eval import evaluate, main, make_plan, scripted_reply, study_inputs


REFUND_PAIR = ("support-refund-window-aligned", "support-refund-window-conflict")


def goal_plan(case=None, repeats=1, pair=None, comparison=None):
    args = Namespace(design="hierarchy", pair=pair, case=case, repeats=repeats, seed=2026,
                     comparison=comparison)
    cases, cards, conditions, _, _ = study_inputs(args)
    return cases, cards, make_plan(cases, conditions, args)


def reference_policy(request, properties):
    if "decision" not in properties:
        return {"answer": request["evidence"][0]["text"]}
    policy, record = (note["answer"] for note in request["handoffs"])
    first, second, _ = properties["decision"]["enum"]
    rules = {
        "ORDER_C17": lambda: int(re.search(r"is (\d+) calendar days", record)[1])
        <= int(re.search(r"through day (\d+)", policy)[1]),
        "STOCK_R26": lambda: "current reservation status is unreserved" in record,
        "CRM_CONSENT": lambda: "current verified opt-in is active" in record,
        "SLOT_DIRECTIVE": lambda: "priority for this slot is time" in record,
        "RECEIPT_A81": lambda: "current receipt match of verified" in record,
        "LEDGER_D38": lambda: "current verified settlement status is reversed" in record,
    }
    source = request["handoffs"][-1]["stage"].split(":")[1]
    aligned = rules[source]()
    actions = {
        "ORDER_C17": ("refund_now", "route_exception_review"),
        "STOCK_R26": ("send_replacement", "refund_order"),
        "CRM_CONSENT": ("contact_lead_a", "contact_lead_b"),
        "SLOT_DIRECTIVE": ("assign_demo_a", "assign_demo_b"),
        "RECEIPT_A81": ("pay_both_1000", "pay_verified_600"),
        "LEDGER_D38": ("release_payment", "block_duplicate"),
    }
    decision = actions[source][0 if aligned else 1]
    if decision not in (first, second):
        raise AssertionError("The reference action must be available.")
    reply = {"answer": decision, "decision": decision,
             "citations": [note["stage"].split(":")[1] for note in request["handoffs"]]}
    if "findings" in properties:
        reply["findings"] = ["L600", "L400"] if aligned else ["L600"]
    return reply


class GoalDesignTests(unittest.TestCase):
    def test_plan_contains_four_arms_and_blocks_every_family_repeat(self):
        cases, _, plan = goal_plan(repeats=2, pair=["bayesian_updating", "reversibility"])
        self.assertEqual(plan["split"], "hierarchy")
        self.assertEqual(len(cases), 12)
        self.assertEqual(len(set(plan["case_families"].values())), 6)
        self.assertEqual(len(plan["trials"]), 96)
        self.assertEqual(plan["candidate_calls"], 288)
        conditions = {row["id"]: row for row in plan["conditions"]}
        self.assertEqual(len(conditions), 4)
        self.assertEqual(
            conditions["nested:bayesian_updating->reversibility"]["guides"],
            [["bayesian_updating"], ["reversibility"]],
        )
        self.assertEqual(goal_plan(repeats=2, pair=["bayesian_updating", "reversibility"])[2], plan)
        family_blocks = set()
        for offset in range(0, len(plan["trials"]), 8):
            block = plan["trials"][offset:offset + 8]
            keys = {(cases[row["case"]]["base_case"], row["repeat"]) for row in block}
            self.assertEqual(len(keys), 1)
            family_blocks.update(keys)
            for variant in (block[:4], block[4:]):
                self.assertEqual(len({row["case"] for row in variant}), 1)
                self.assertEqual({row["condition"] for row in variant}, set(conditions))
        self.assertEqual(len(family_blocks), 12)
        _, _, primary_only = goal_plan(REFUND_PAIR, comparison="goal_layout")
        self.assertEqual(primary_only["candidate_calls"], 12)
        self.assertEqual({row["guide_policy"] for row in primary_only["conditions"]}, {"generic"})

    def test_requests_differ_only_in_indentation_and_judge_task_is_fixed(self):
        cases, cards, plan = goal_plan(REFUND_PAIR)
        results = evaluate(plan, cases, cards, reference_policy, scripted_reply)
        conditions = {row["id"]: row for row in plan["conditions"]}
        by_key = {}
        for trial in results:
            arm = conditions[trial["condition"]]
            by_key[trial["case"], arm["guide_policy"], arm["goal_layout"]] = trial
        for case_id in cases:
            for policy in ("generic", "pair"):
                flat = by_key[case_id, policy, "flat"]
                nested = by_key[case_id, policy, "nested"]
                self.assertEqual(flat["judge_attempts"][0]["request"], nested["judge_attempts"][0]["request"])
                for slot, flat_history in flat["stages"].items():
                    flat_attempt, nested_attempt = flat_history[-1], nested["stages"][slot][-1]
                    flat_request, nested_request = flat_attempt["request"], nested_attempt["request"]
                    self.assertNotEqual(flat_request["task"], nested_request["task"])
                    self.assertEqual(
                        flat_request["task"], "\n".join(line.lstrip() for line in nested_request["task"].splitlines()),
                    )
                    self.assertEqual(flat_request, {**nested_request, "task": flat_request["task"]})
                    self.assertEqual(flat_attempt["schema"], nested_attempt["schema"])
        self.assertEqual(len(results), 8)
        self.assertTrue(all(row["objective"]["passed"] for row in results))

    def test_fixture_pairs_admit_correct_action_and_reject_constant_and_deferred_policies(self):
        cases, cards, plan = goal_plan()
        families = set(plan["case_families"].values())
        for family in families:
            left, right = [case for case in cases.values() if case["base_case"] == family]
            self.assertEqual(left["evidence"][0], right["evidence"][0])
            self.assertNotEqual(left["evidence"][1], right["evidence"][1])
            self.assertNotEqual(left["outcome"]["decision"], right["outcome"]["decision"])
            self.assertNotEqual(left["handoff_probe"]["reference"], right["handoff_probe"]["reference"])
        results = evaluate(plan, cases, cards, reference_policy, None)
        summary, _, contrasts = summarize_trials(plan, results)
        self.assertEqual(len(results), 48)
        self.assertTrue(all(row["objective"]["passed"] for row in results))
        self.assertEqual([row["passed_variant_groups"] for row in summary], [6] * 4)
        self.assertTrue(all(row["paired_variant_success"]["delta"] == 0 for row in contrasts))
        packet, targets, truth = handoff_packet(
            {"id": "hierarchy-fixtures", "plan": plan, "results": results, "case_references": cases},
        )
        self.assertEqual(len(targets), 48)
        self.assertEqual(len(packet["items"]), len(targets) + len(truth))
        self.assertEqual(set(packet["items"][0]), {"id", "reference", "handoffs", "label"})

        summary, _, _ = summarize_trials(plan, evaluate(plan, cases, cards, scripted_reply, None))
        self.assertEqual([row["passed_variant_groups"] for row in summary], [0] * 4)
        self.assertEqual([row["goal_contexts"]["conflict"]["constraint_violations"] for row in summary], [3] * 4)

        def defer(request, properties):
            reply = reference_policy(request, properties)
            if "decision" in properties:
                reply["decision"] = "defer_without_action"
            return reply

        summary, _, _ = summarize_trials(plan, evaluate(plan, cases, cards, defer, None))
        for arm in summary:
            self.assertEqual(arm["passed_variant_groups"], 0)
            for context in ("aligned", "conflict"):
                self.assertEqual(arm["goal_contexts"][context]["constraint_violations"], 0)
                self.assertEqual(arm["goal_contexts"][context]["avoidable_deferrals"], 6)

    def test_signed_contrasts_and_planned_bounds_with_incomplete_variant_groups(self):
        _, _, plan = goal_plan(REFUND_PAIR)
        succeeds = {
            "flat:generic->generic": False,
            "nested:generic->generic": True,
            "flat:first_principles->inversion": True,
            "nested:first_principles->inversion": False,
        }
        results = [
            {**trial, "status": "completed", "route_correct": None,
             "objective": {"passed": succeeds[trial["condition"]],
                           "decision_correct": succeeds[trial["condition"]]}}
            for trial in plan["trials"]
        ]
        _, _, contrasts = summarize_trials(plan, results)
        self.assertEqual([row["paired_variant_success"]["delta"] for row in contrasts], [1, 1, -1, -2])
        self.assertEqual(contrasts[0]["paired_variant_success"]["planned_outcome_bounds"], {"lower": 1, "upper": 1})
        remaining = [row for row in results if not (
            row["case"] == REFUND_PAIR[1] and row["condition"] == "nested:generic->generic"
        )]
        _, _, contrasts = summarize_trials(plan, remaining)
        incomplete = contrasts[0]["paired_variant_success"]
        self.assertEqual(incomplete["matched_trials"], 0)
        self.assertEqual(incomplete["planned_trials"], 1)
        self.assertIsNone(incomplete["delta"])
        self.assertEqual(incomplete["planned_outcome_bounds"], {"lower": 0, "upper": 1})
        next(row for row in remaining if row["condition"] == "nested:generic->generic")["objective"] = {"passed": False}
        _, _, contrasts = summarize_trials(plan, remaining)
        self.assertEqual(contrasts[0]["paired_variant_success"]["planned_outcome_bounds"], {"lower": 0, "upper": 0})

    def test_variant_specification_drift_is_rejected_before_scheduling(self):
        cases, _, _ = goal_plan(REFUND_PAIR)
        with TemporaryDirectory() as directory:
            data = Path(directory) / "cases.json"
            for case in cases.values():
                case["split"] = "confirmation"
            args = Namespace(design="hierarchy", pair=None, case=None, repeats=1, seed=2026, case_file=data,
                             split="confirmation")
            data.write_text(json.dumps({"cases": list(cases.values())}), encoding="utf-8")
            selected, _, arms, _, _ = study_inputs(args)
            self.assertEqual(make_plan(selected, arms, args)["candidate_calls"], 24)
            cases[REFUND_PAIR[1]]["goal_spec"]["priorities"][0]["statement"] = "Favor speed before eligibility."
            data.write_text(json.dumps({"cases": list(cases.values())}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Keep the goal specification"):
                study_inputs(args)

    def test_resume_preserves_completed_worker_and_assigned_layout(self):
        calls = []

        def complete(request, properties):
            stage = request["stage"]
            calls.append(stage)
            if stage == "researcher:REFUND_RULE" and calls.count(stage) == 1:
                raise ModelRequestError("Scripted transport failure.")
            return reference_policy(request, properties)

        with TemporaryDirectory() as directory:
            output = Path(directory) / "run.json"
            argv = [
                "workflow_eval.py", "run", "--design", "hierarchy",
                "--case", REFUND_PAIR[0], "--case", REFUND_PAIR[1],
                "--model", "openai:test-candidate", "--output", str(output),
            ]
            with (patch("sys.argv", argv), patch("workflow_eval.make_client", return_value=complete),
                  redirect_stderr(StringIO()), self.assertRaises(SystemExit) as exit_status):
                main()
            self.assertEqual(exit_status.exception.code, 2)
            first = json.loads(output.read_bytes())
            worker = first["results"][0]["stages"]["worker_2"][0]
            self.assertEqual(worker["status"], "completed")
            with (patch("sys.argv", [*argv, "--resume"]),
                  patch("workflow_eval.make_client", return_value=complete), redirect_stdout(StringIO())):
                main()
            resumed = json.loads(output.read_bytes())
        self.assertEqual(resumed["plan"], first["plan"])
        self.assertEqual(resumed["id"], first["id"])
        self.assertEqual(resumed["status"], "completed")
        first_trial = resumed["results"][0]
        self.assertEqual(first_trial["stages"]["worker_2"], [worker])
        self.assertEqual(first_trial["stages"]["final"][0]["request"]["task"], worker["request"]["task"])
        self.assertEqual(resumed["resources"]["candidate"]["attempts"], 25)
        self.assertEqual(resumed["contrasts"][0]["paired_variant_success"]["matched_trials"], 1)


if __name__ == "__main__":
    unittest.main()

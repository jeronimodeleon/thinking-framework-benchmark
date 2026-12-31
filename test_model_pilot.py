"""Check crossed model assignments, evidence delivery, paired outcomes and token accounting."""

from collections import Counter
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from model_api import ModelReply, ModelRequestError, make_client
from model_pilot import DEFAULT_CONFIG, ROLES, build_plan, execute, model_audit, report, run_study
from model_pilot_cost import usage_cost
from workflow_pilot import reference_responder


def study(suite="core", repeats=1):
    return build_plan(suite, json.loads(DEFAULT_CONFIG.read_text()), repeats)


def clients_for(plan, cases):
    def client(role):
        name = plan["settings"]["models"][role]["id"].split(":")[1]
        reference = reference_responder(cases)

        def complete(request, properties):
            return ModelReply(reference(request, properties), {
                "provider": "openai", "model": name,
                "usage": {"input_tokens": 100, "input_tokens_details": {"cached_tokens": 10},
                          "output_tokens": 50, "output_tokens_details": {"reasoning_tokens": 20}},
            })

        return complete

    return {role: client(role) for role in ROLES}


class ModelPilotTests(unittest.TestCase):
    def test_matched_schedule_and_budget(self):
        for suite, count, calls, usd, cap in (("core", 2, 240, 3.0618, 6.4638),
                                               ("expanded", 13, 1640, 20.9547, 44.2017)):
            plan, cases, _ = study(suite)
            self.assertEqual(len(cases), 20)
            self.assertEqual(set(Counter(plan["case_families"].values()).values()), {2})
            self.assertEqual(len(plan["schedule"]), 40 * count)
            self.assertEqual(len(set(map(tuple, plan["schedule"]))), 40 * count)
            self.assertEqual(plan["budget"]["calls"], calls)
            self.assertEqual(plan["budget"]["estimated_usd"], usd)
            self.assertEqual(plan["budget"]["at_output_cap_usd"], cap)
            self.assertEqual(plan["first_family_budget"]["calls"], calls // 10)
            doubled = study(suite, 2)[0]
            self.assertAlmostEqual(doubled["budget"]["estimated_usd"], 2 * usd)
            self.assertEqual(doubled["budget"]["calls"], 2 * calls)
            self.assertEqual(sum(bool(c.get("primary")) for c in plan["contrasts"]), 1)
            for c in plan["contrasts"]:
                if c["comparison"] not in ("extra_generic_pass", "extend_chain"):
                    self.assertEqual(len({len(plan["context_slots"][arm]) for arm in c["terms"]}), 1)

    def test_all_chains_isolate_the_final_and_use_one_model(self):
        plan, cases, cards = study("expanded")
        rows = execute(plan, cases, cards, clients_for(plan, cases))
        arms = {c["id"]: c for c in plan["conditions"]}
        final_requests = {}
        for row in rows:
            arm = arms[row["condition"]]
            self.assertEqual(row["status"], "completed")
            stages = row["stages"]
            previous = []
            for slot, guide in zip(stages, [*arm["chain"], "generic"], strict=True):
                (call,) = stages[slot]
                self.assertEqual(call["guides"], [guide])
                self.assertEqual(call["request"]["context"], previous)
                self.assertEqual("openai:" + call["provider"]["model"],
                                 plan["settings"]["models"][arm["role"]]["id"])
                if slot != "final":
                    self.assertEqual(call["request"]["evidence"], cases[row["case"]]["evidence"])
                    previous = call["output"]["claims"]
                else:
                    self.assertEqual(call["request"]["evidence"], [])
                    self.assertEqual(call["request"]["handoffs"], [])
                    self.assertEqual(final_requests.setdefault(row["case"], call["request"]), call["request"])
        result = report(plan, rows, "run")
        self.assertTrue(result["complete"])
        self.assertTrue(result["model_audit"]["distinct_and_stable"])
        self.assertEqual(result["primary"]["both"], 10)
        self.assertEqual(sum(s["candidate_resources"]["attempts"] for s in result["summaries"]), 1640)
        self.assertTrue(all(s["passed_variant_groups"] == 10 for s in result["summaries"]))
        self.assertTrue(all(c["paired_variant_success"]["delta"] == 0 for c in result["contrasts"]))
        by_arm = {s["condition"]: s for s in result["summaries"]}
        self.assertIsNone(by_arm["small:fp"]["context"]["fact_transitions"])
        long = by_arm["frontier:fp_inversion_sensitivity"]["context"]
        self.assertEqual(long["adjacent_transitions"]["verify_to_recheck"]["matched"], 20)

    def test_third_pass_delivery_and_action_are_distinct_endpoints(self):
        plan, cases, cards = study("expanded")
        clients = clients_for(plan, cases)
        complete = clients["small"]

        def drop_packet(request, properties):
            reply = complete(request, properties)
            if request["stage"] == "recheck" and request["guide"] == [cards["sensitivity_analysis"]]:
                reply["claims"] = []
            return reply

        clients["small"] = drop_packet
        result = report(plan, execute(plan, cases, cards, clients), "run")
        contrast = next(c for c in result["contrasts"]
                        if c["comparison"] == "third_guide" and c["role"] == "small")
        self.assertEqual(contrast["delivered_context"]["verify"]["recall"]["delta"], 0)
        self.assertEqual(contrast["handoff_to_final"]["recall"]["delta"], -1)
        self.assertEqual(contrast["paired_variant_success"]["delta"], -1)
        self.assertEqual(contrast["packet_decision_success"]["delta"], 0)
        self.assertGreater(contrast["final_action_success"]["delta"], -1)

    def test_lift_interaction_and_primary_direction(self):
        plan, cases, cards = study()
        rows = execute(plan, cases, cards, clients_for(plan, cases))
        first, second = list(dict.fromkeys(plan["case_families"].values()))[:2]
        for row in rows:
            family = plan["case_families"][row["case"]]
            if ((family == first and row["condition"] == "frontier:generic_2")
                    or (family in (first, second) and row["condition"] == "small:generic_2")):
                row["objective"]["decision_correct"] = False
                row["objective"]["passed"] = False
        result = report(plan, rows, "run")
        self.assertEqual(result["primary"]["treatment_only"], 1)
        self.assertAlmostEqual(result["primary"]["delta"], .1)
        effects = {(c["comparison"], c.get("role")): c["paired_variant_success"]["delta"]
                   for c in result["contrasts"]}
        self.assertAlmostEqual(effects["guide_lift", "small"], .2)
        self.assertAlmostEqual(effects["guide_lift", "frontier"], .1)
        self.assertAlmostEqual(effects["small_minus_frontier_lift", None], .1)

    def test_invalid_is_a_failure_and_absent_transport_is_missing(self):
        plan, cases, cards = study()
        clients = clients_for(plan, cases)
        clients["small"] = lambda request, properties: {}
        rows = execute(plan, cases, cards, clients, preflight=True)
        result = report(plan, rows, "run")
        self.assertFalse(result["complete"])
        self.assertFalse(result["model_audit"]["distinct_and_stable"])
        self.assertEqual(result["primary"]["control_only"], 1)
        self.assertEqual(result["primary"]["unmatched"], 9)
        self.assertEqual(result["primary"]["planned_outcome_bounds"], {"lower": -1, "upper": .8})
        primary = next(c for c in result["contrasts"] if c.get("primary"))
        self.assertEqual(primary["handoff_to_final"]["recall"]["delta"], -1)

    def test_resume_skips_received_calls_and_rejects_manifest_drift(self):
        plan, cases, cards = study()
        clients = clients_for(plan, cases)
        calls = []

        def make(spec, limit, *, reasoning_effort):
            self.assertEqual((limit, reasoning_effort), (1200, "low"))
            role = next(k for k, m in plan["settings"]["models"].items() if m["id"] == spec)

            def complete(request, properties):
                calls.append(request["stage"])
                if len(calls) == 2:
                    raise ModelRequestError("transport")
                return clients[role](request, properties)
            return complete

        with TemporaryDirectory() as tmp, patch("model_pilot.make_client", side_effect=make):
            path = Path(tmp)
            with self.assertRaisesRegex(ValueError, "transport"):
                run_study("run", plan, cases, cards, path)
            partial = json.loads((path / "report.json").read_text())
            self.assertEqual(partial["primary"]["matched_trials"], 0)
            self.assertEqual(partial["model_audit"]["unpriced_attempts"], 1)
            self.assertIsNone(partial["primary"]["delta"])
            with self.assertRaisesRegex(ValueError, "empty"):
                run_study("run", plan, cases, cards, path)
            changed = deepcopy(plan)
            changed["settings"]["reasoning_effort"] = "medium"
            with self.assertRaisesRegex(ValueError, "original"):
                run_study("run", changed, cases, cards, path, resume=True)
            with self.assertRaisesRegex(ValueError, "original"):
                run_study("demo", plan, cases, cards, path, resume=True)
            result = run_study("run", plan, cases, cards, path, resume=True)
            self.assertTrue(result["complete"])
            self.assertEqual(calls[:4], ["extract", "verify", "verify", "final"])
            self.assertEqual(len(calls), 241)
            self.assertEqual(result["model_audit"]["unpriced_attempts"], 1)
            run_study("run", plan, cases, cards, path, resume=True)
            self.assertEqual(len(calls), 241)

    def test_preflight_is_a_prefix_of_the_full_schedule(self):
        plan, cases, cards = study()
        with TemporaryDirectory() as tmp, patch("model_pilot.make_client") as make:
            path = Path(tmp)
            pre = run_study("demo", plan, cases, cards, path, preflight=True)
            self.assertEqual(pre["primary"]["matched_trials"], 1)
            before = (path / "trial-00000.json").read_bytes()
            result = run_study("demo", plan, cases, cards, path, resume=True)
            self.assertEqual(result["primary"]["matched_trials"], 10)
            self.assertEqual(before, (path / "trial-00000.json").read_bytes())
            make.assert_not_called()

    def test_distinguish_cached_input_reasoning_and_unknown_usage(self):
        plan, cases, cards = study()
        rows = execute(plan, cases, cards, clients_for(plan, cases), preflight=True)
        audit = model_audit(plan, rows)
        self.assertAlmostEqual(audit["roles"]["frontier"]["cost"]["reported_usage_usd"],
                               12 * (90 * 8 + 10 * .4 + 50 * 40) / 1_000_000)
        rates = plan["settings"]["models"]["small"]["usd_per_million"]
        self.assertIsNone(usage_cost([{}], rates)["reported_usage_usd"])
        self.assertEqual(usage_cost([{}], rates)["unpriced"], 1)
        rows[0]["stages"]["final"][0]["provider"]["model"] = "unexpected"
        self.assertFalse(model_audit(plan, rows)["distinct_and_stable"])

    def test_invalid_configuration_fails_before_requests(self):
        for override in ({"estimated_output_tokens": 1500}, {"max_output_tokens": 0},
                         {"reasoning_effort": "auto"}):
            settings = json.loads(DEFAULT_CONFIG.read_text())
            with self.assertRaises(ValueError):
                build_plan("core", {**settings, **override})
        settings["models"]["small"] = settings["models"]["frontier"]
        with self.assertRaisesRegex(ValueError, "distinct"):
            build_plan("core", settings)

    @patch.dict("os.environ", OPENAI_API_KEY="test")
    def test_responses_api_explicit_effort(self):
        envelope = {"status": "completed", "model": "test", "output": [
            {"type": "message", "content": [{"type": "output_text", "text": '{"answer":"ok"}'}]},
        ]}
        for effort in ("low", None):
            with patch("model_api.urlopen", return_value=StringIO(json.dumps(envelope))) as send:
                make_client("openai:test", 1200, reasoning_effort=effort)({}, {"answer": {"type": "string"}})
                body = json.loads(send.call_args.args[0].data)
                self.assertEqual(body["max_output_tokens"], 1200)
                self.assertEqual(body.get("reasoning"), {"effort": "low"} if effort else None)

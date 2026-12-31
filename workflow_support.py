"""Measure a single information choice and handoff under the support desk clock."""

from collections import Counter
from hashlib import sha256
from statistics import fmean

from benchmark import GENERIC, ordered
from model_api import ModelOutputError
from simulator import ACTIONS, SupportDesk
from workflow_runtime import decode_answer, recorded_call


SUPPORT_STAGES = ("investigate", "interpret", "final")


def support_cases(scenarios, study):
    cases = {}
    for scenario in scenarios:
        cases[scenario["id"]] = {
            "id": scenario["id"], "base_case": scenario["base_case"], "split": scenario["split"],
            "workflow": "support", "scenario": scenario, "settings": study,
        }
    if len(cases) != len(scenarios):
        raise ValueError("Use unique support scenario IDs.")
    splits, counts = {}, Counter()
    for c in cases.values():
        if splits.setdefault(c["base_case"], c["split"]) != c["split"]:
            raise ValueError("Keep support variants in the same split.")
        counts[c["base_case"]] += 1
    if set(counts.values()) != {2}:
        raise ValueError("Define two variants per support family.")
    return cases


def event_seed(seed, family, repeat):
    key = f"{seed}/{family}/{repeat}".encode()
    return int.from_bytes(sha256(key).digest()[:8], "big")


def support_arms(pair):
    first, second = pair or ("ach", "bayesian_updating")
    return [ordered(a, b) for a in (GENERIC, first) for b in (GENERIC, second)]


def support_contrasts(conditions):
    control, late, early, both = [arm["id"] for arm in conditions]
    return [
        {"comparison": "guide_lift", "primary": True, "terms": {both: 1, control: -1}},
        {"comparison": "investigation", "terms": {early: 1, control: -1}},
        {"comparison": "investigation", "terms": {both: 1, late: -1}},
        {"comparison": "interpretation", "terms": {late: 1, control: -1}},
        {"comparison": "interpretation", "terms": {both: 1, early: -1}},
    ]


def run_support(case, condition, cards, complete, stages, checkpoint, collect, seed):
    """Regenerate the simulated observation from the recorded tool and event seed on resume."""
    desk = SupportDesk(case["scenario"], case["settings"], seed)
    task = {"incident": case["scenario"]["summary"], "horizon_minutes": desk.horizon,
            "urgent_response_target_minutes": desk.target, "minimum_on_time_fraction": desk.pass_threshold,
            "staff_minutes_cap": desk.staff_cap, "billing_must_remain_staffed": True}
    first, second = condition["guides"]

    def step(slot, guides, instruction, properties, **inputs):
        request = {"stage": slot, "task": task, "instruction": instruction,
                   "guide": [cards[g] for g in guides], **inputs}

        def decode(reply):
            result = decode_answer(reply, properties)
            if slot == "interpret" and len(result["answer"]) > 600:
                raise ModelOutputError("The support handoff exceeds 600 characters.")
            return result

        attempt = recorded_call(complete, request, properties, decode, stages[slot], checkpoint,
                                guides=guides, evidence_ids=[])
        collect(attempt)
        return attempt["output"]

    tools = desk.available_tools()
    text = {"type": "string"}
    choice = step("investigate", first, "Select one check to distinguish plausible causes within the time budget. "
                  "Use the guide and state the purpose of the check.",
                  {"answer": text, "tool": {"type": "string", "enum": list(tools)}}, tools=tools)
    observation = desk.read(choice["tool"])
    note = step("interpret", second, "Use the guide to assess the observation. Report the evidence and its "
                "implications for the decision maker in at most 600 characters.",
                {"answer": text}, observation=observation)
    final = step("final", [GENERIC], "Select one intervention using the incident and received note. "
                 "Meet the urgent service target and staffing constraints. Explain the choice briefly.",
                 {"answer": text, "decision": {"type": "string", "enum": list(ACTIONS)}},
                 actions=ACTIONS, handoff={"minute": desk.minute, "note": note["answer"]})
    result = desk.finish(final["decision"])
    return {"observation": observation, "service": result, "decision": final["decision"],
            "objective": {"passed": result["pass"], "decision_correct": result["pass"]}}


def support_reference(request, properties):
    """Apply a deterministic traffic or audit policy using only observations visible at each stage."""
    if request["stage"] == "investigate":
        tool = "audit_routing" if "customer reported" in request["task"]["incident"] else "inspect_traffic"
        return {"answer": "Check the reported routing problem or the rate of new tickets.", "tool": tool}
    if request["stage"] == "interpret":
        obs = request["observation"]["observation"]
        if "wrong_routes" in obs:
            return {"answer": "routing fault" if obs["wrong_routes"] else "demand surge"}
        arrivals = obs["urgent_arrivals_in_prior_window"]
        return {"answer": "demand surge" if arrivals > 8 else "routing fault" if arrivals > 5 else "normal"}
    action = {"routing fault": "rollback_pilot", "demand surge": "add_overflow", "normal": "hold"}
    return {"answer": "Act on the reported diagnosis.", "decision": action[request["handoff"]["note"]]}


def support_summary(trials):
    outcomes = [row["service"] for row in trials if "service" in row]
    tools = Counter(a[-1]["output"]["tool"] for trial in trials
                    if (a := trial["stages"]["investigate"]) and a[-1]["status"] == "completed")
    return {"tools": dict(tools), "observed": len(outcomes),
            "guardrail_violations": sum(o["constraint_violation"] for o in outcomes),
            "means": {k: fmean(o[k] for o in outcomes) if outcomes else None
                      for k in ("urgent_sla_rate", "commit_minute", "staff_minutes", "urgent_missed")}}

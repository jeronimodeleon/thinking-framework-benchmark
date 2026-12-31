"""Cross matched policy cases with fixed-receiver orchestration patterns."""

from concurrent.futures import ThreadPoolExecutor

from benchmark import GENERIC, ordered
from model_api import ModelOutputError
from workflow_context import (
    CLAIM_PROPERTIES, CONTEXT_BYTE_LIMIT, PASS_INSTRUCTIONS, context_bytes, decode_context, fact_key,
    reference_claims, source_facts,
)
from workflow_pilot import as_claims, reference_responder
from workflow_runtime import decode_answer, recorded_call


PATTERNS = {
    "sequence": ("extract", "verify", "final"),
    "handoff": ("extract", "verify", "final"),
    "parallel": ("worker_1", "worker_2", "verify", "final"),
    "review": ("extract", "reviewer", "verify", "final"),
}


def workflow_arms(patterns, pair):
    assignments = [pair] if pair else [("first_principles", "inversion"),
                                       ("first_principles", "sensitivity_analysis")]
    arms = []
    for pattern in patterns:
        for guides in [(GENERIC, GENERIC), *assignments]:
            arm = ordered(*guides)
            arms.append({**arm, "id": f"{pattern}:{arm['id']}", "pattern": pattern})
    return arms


def workflow_contrasts(conditions):
    comparisons = []
    for pattern in PATTERNS:
        arms = [row["id"] for row in conditions if row["pattern"] == pattern]
        if not arms:
            continue
        comparisons.append({"comparison": "guide_lift", "primary": True, "pattern": pattern,
                            "terms": {arms[1]: 1, arms[0]: -1}})
        if len(arms) == 3:
            for label, control in (("sensitivity_lift", arms[0]), ("verifier_change", arms[1])):
                comparisons.append({"comparison": label, "pattern": pattern,
                                    "terms": {arms[2]: 1, control: -1}})
    # Differences of paired guide effects use the same families across both patterns.
    primary = {c["pattern"]: c["terms"] for c in comparisons if c.get("primary")}
    if "sequence" in primary:
        baseline = {arm: -weight for arm, weight in primary["sequence"].items()}
        for pattern, terms in primary.items():
            if pattern != "sequence":
                comparisons.append({"comparison": "workflow_interaction", "pattern": pattern,
                                    "reference_pattern": "sequence", "terms": {**terms, **baseline}})
    return comparisons


def reader_sources(case):
    """Partition whole records so the required claims fit both half-packets."""
    first, second = [], []
    for record in case["evidence"]:
        group = first if record["id"] == case["reader_source"] else second
        group.append(record)
    return first, second


def configure_sources(case, spec):
    routes = spec["specialists"]
    hidden = set(routes.items())
    required = set(map(fact_key, case["context_spec"]["required"]))
    target = fact_key(case["context_spec"]["decisive"])
    if (set(routes) != {r["id"] for r in case["evidence"]} or len(routes) < 2
            or not hidden <= source_facts(case).keys() or hidden & required != {target}):
        raise ValueError(f"Expose one route for the controlling fact and distinct decoys in {case['id']}.")
    case["specialists"] = routes
    case["reader_source"] = spec["reader_source"]
    for records in reader_sources(case):
        visible = {r["id"] for r in records}
        claims = [c for c in reference_claims(case) if c["source"] in visible]
        if (not claims or len(claims) > case["context_spec"]["max_claims"] // 2
                or context_bytes(claims) > CONTEXT_BYTE_LIMIT // 2):
            raise ValueError(f"Required facts do not fit the reader allocation in {case['id']}.")


def build_handoff(case, condition, cards, complete, stages, checkpoint, collect, diagnostics):
    """Only the verified claims pass to the common final decision stage."""
    pattern = condition["pattern"]
    first, second = condition["guides"]
    evidence = case["evidence"]
    limit = case["context_spec"]["max_claims"]

    def write(slot, guides, records, previous, instruction, *, divisor=1, routes=None, feedback=None):
        cap, size = limit // divisor, CONTEXT_BYTE_LIMIT // divisor
        request = {
            "stage": slot, "task": case["task"],
            "instruction": instruction + " Use the supplied guide where relevant. "
                           "Copy exact source, field and value strings from the records or received claims. "
                           "Respect both context limits.",
            "evidence": records, "guide": [cards[key] for key in guides], "context": previous,
            "context_budget": {"max_claims": cap, "max_bytes": size},
        }
        properties = dict(CLAIM_PROPERTIES)
        if routes:
            request["available_specialists"] = routes
            properties["route"] = {"type": "string", "enum": list(routes)}
        if feedback is not None:
            request["review"] = feedback

        def decode(reply):
            output = decode_context(case, reply)
            if len(reply["claims"]) > cap or context_bytes(output["claims"]) > size:
                raise ModelOutputError("Reader exceeded its share of the context budget.")
            if routes:
                if reply.get("route") not in routes:
                    raise ModelOutputError("Select one listed specialist.")
                output["route"] = reply["route"]
            visible = {fact_key(claim) for claim in as_claims(records)}
            if any(fact_key(c) not in visible and c not in previous for c in output["claims"]):
                raise ModelOutputError("A claim refers to a field unavailable to this agent.")
            return output

        return recorded_call(complete, request, properties, decode, stages[slot], checkpoint,
                             guides=guides, evidence_ids=[r["id"] for r in records])

    instruction = PASS_INSTRUCTIONS["verify"]
    feedback = None
    if pattern == "parallel":
        with ThreadPoolExecutor(max_workers=2) as pool:
            tasks = [
                pool.submit(write, f"worker_{i}", first, records, [],
                            "Extract decision evidence from your assigned records.", divisor=2)
                for i, records in enumerate(reader_sources(case), 1)
            ]
            attempts = [task.result() for task in tasks]
        collect(*attempts)
        merged = decode_context(case, {"claims": [c for step in attempts for c in step["output"]["claims"]]})
        diagnostics["merged_context_score"] = merged["context_score"]
        packet = merged["claims"]
        evidence = []
        instruction = "Reconcile the two readers' combined claims. Keep the facts needed to apply the rule."
    elif pattern == "handoff":
        routes = case["specialists"]
        public = [{"id": r["id"], "facts": {k: v for k, v in r["facts"].items() if k != routes[r["id"]]}}
                  for r in evidence]
        attempt = write("extract", first, public, [],
                        "Send the necessary public facts. Select the one specialist whose listed field "
                        "would resolve the missing requirement.", routes=routes)
        collect(attempt)
        packet = attempt["output"]["claims"]
        selected = attempt["output"]["route"]
        diagnostics["route_correct"] = selected == case["context_spec"]["decisive"]["source"]
        evidence = [r for r in evidence if r["id"] == selected]
        instruction = "As the selected specialist, combine your record with the public facts in the handoff."
    else:
        attempt = write("extract", first, evidence, [], PASS_INSTRUCTIONS["extract"])
        collect(attempt)
        packet = attempt["output"]["claims"]
        if pattern == "review":
            request = {
                "stage": "reviewer", "task": case["task"], "evidence": evidence, "context": packet,
                "guide": [cards[key] for key in second],
                "instruction": "Review the draft against the records using the guide. Identify any missing "
                               "or incorrect prerequisites and suggest repairs in at most 600 characters.",
            }
            props = {"answer": {"type": "string"}}

            def review(reply):
                result = decode_answer(reply, props)
                if len(result["answer"]) > 600:
                    raise ModelOutputError("The review exceeds 600 characters.")
                return result

            critique = recorded_call(complete, request, props, review, stages["reviewer"], checkpoint,
                                     guides=second, evidence_ids=[r["id"] for r in evidence])
            collect(critique)
            feedback = critique["output"]["answer"]
            second = [GENERIC]
            instruction = "Revise the draft using the review. Check each proposed correction against the records."
    verified = write("verify", second, evidence, packet, instruction, feedback=feedback)
    collect(verified)
    return verified["output"]["claims"]


def workflow_reference(cases):
    """Use only presented records and received claims to construct offline packets."""
    by_task = {c["task"]: c for c in cases.values()}
    decide = reference_responder(cases)

    def complete(request, properties):
        if request["stage"] == "final":
            return decide(request, properties)
        if request["stage"] == "reviewer":
            return {"answer": "Check every required field against the designated source before forwarding."}
        spec = by_task[request["task"]]["context_spec"]
        required = set(map(fact_key, spec["required"]))
        available = {fact_key(c): c for c in [*request["context"], *as_claims(request["evidence"])]}
        reply = {"claims": [available[key] for key in sorted(required & available.keys())]}
        if "route" in properties:
            reply["route"] = next(s for s, f in request["available_specialists"].items() if (s, f) in required)
        return reply

    return complete

"""Define and score the source claims sent between context builders."""

from collections import Counter, defaultdict
from statistics import fmean

from model_api import ModelOutputError, object_schema, render_input
from workflow_runtime import RECEIVED_STATUSES


CONTEXT_PASSES = ("extract", "verify")
CONTEXT_BYTE_LIMIT = 2048
CLAIM_FIELDS = ("source", "field", "value")
CLAIM_PROPERTIES = {
    "claims": {"type": "array", "items": object_schema({key: {"type": "string"} for key in CLAIM_FIELDS})},
}
PASS_INSTRUCTIONS = {
    "extract": "Select the source facts needed to decide the task, including relevant constraints and contrary evidence.",
    "verify": "Verify the received claims against the source records. Carry forward the relevant facts and restore "
              "missing facts that could change the decision.",
}


def fact_key(reference):
    return reference["source"], reference["field"]


def source_facts(case):
    return {(record["id"], field): value for record in case["evidence"] for field, value in record["facts"].items()}


def reference_claims(case):
    facts = source_facts(case)
    return [
        {"source": source, "field": field, "value": facts[source, field]}
        for source, field in sorted(map(fact_key, case["context_spec"]["required"]))
    ]


def context_bytes(claims):
    return len(render_input(claims).encode("utf-8"))


def validate_context_case(case):
    spec = case["context_spec"]
    if "outcome" not in case or not case["evidence"]:
        raise ValueError(f"Define source records and a scored outcome for {case['id']}.")
    for record in case["evidence"]:
        facts = record["facts"]
        if not isinstance(facts, dict) or not facts or any(
            not field.strip() or not isinstance(value, str) or not value.strip() for field, value in facts.items()
        ):
            raise ValueError(f"Define named source facts with string values for {case['id']}.")
    facts = source_facts(case)
    required = [fact_key(item) for item in spec["required"]]
    if (not required or len(required) != len(set(required)) or any(key not in facts for key in required)
            or fact_key(spec["decisive"]) not in required):
        raise ValueError(f"Define unique required facts and a decisive fact from the sources for {case['id']}.")
    if (type(spec["max_claims"]) is not int or spec["max_claims"] < len(required)
            or context_bytes(reference_claims(case)) > CONTEXT_BYTE_LIMIT):
        raise ValueError(f"The context budget must fit the reference claims for {case['id']}.")


def score_context(case, claims):
    facts = source_facts(case)
    spec = case["context_spec"]
    values = defaultdict(set)
    for claim in claims:
        values[fact_key(claim)].add(claim["value"])

    assessments = []
    for source, field in sorted(map(fact_key, spec["required"])):
        expected = facts[source, field]
        supplied = values[source, field]
        if not supplied:
            status = "missing"
        elif len(supplied) > 1:
            status = "conflicting"
        else:
            status = "correct" if supplied == {expected} else "wrong"
        assessments.append({"source": source, "field": field, "status": status,
                            "expected": expected, "reported": sorted(supplied)})

    correct = sum(item["status"] == "correct" for item in assessments)
    unsupported = [claim for claim in claims if facts.get(fact_key(claim)) != claim["value"]]
    decisive = next(item for item in assessments if fact_key(item) == fact_key(spec["decisive"]))
    return {
        "facts": assessments,
        "unsupported_claims": unsupported,
        "recall": correct / len(assessments),
        "precision": correct / len(claims) if claims else None,
        "decisive_fact_correct": decisive["status"] == "correct",
        "passed": correct == len(assessments) and not unsupported,
        "context_bytes": context_bytes(claims),
    }


def decode_context(case, reply):
    limit = case["context_spec"]["max_claims"]
    claims = reply.get("claims")
    if not isinstance(claims, list) or len(claims) > limit:
        raise ModelOutputError(f"Return at most {limit} source claims.")
    unique = set()
    for claim in claims:
        if (not isinstance(claim, dict) or claim.keys() != set(CLAIM_FIELDS)
                or any(not isinstance(value, str) or not value.strip() for value in claim.values())):
            raise ModelOutputError("Each claim must supply a source, field, and value as nonempty strings.")
        unique.add(tuple(claim[key].strip() for key in CLAIM_FIELDS))
    canonical = [dict(zip(CLAIM_FIELDS, claim)) for claim in sorted(unique)]
    if context_bytes(canonical) > CONTEXT_BYTE_LIMIT:
        raise ModelOutputError(f"The serialized context exceeds {CONTEXT_BYTE_LIMIT} bytes.")
    return {"claims": canonical, "context_score": score_context(case, canonical)}


def fact_transitions(first, last):
    matched = first.keys() & last.keys()
    transitions = Counter()
    for key in matched:
        before, after = (
            {fact_key(fact) for fact in scores[key]["facts"] if fact["status"] == "correct"}
            for scores in (first, last)
        )
        transitions.update(retained=len(before & after), gained=len(after - before), lost=len(before - after))
    return {"matched": len(matched), **{key: transitions[key] for key in ("retained", "gained", "lost")}}


def summarize_context_stages(trials, actions, planned, slots=CONTEXT_PASSES):
    """Count facts gained and lost in valid packets and relate delivery to final actions."""
    packets = {slot: {} for slot in slots}
    estimates = {slot: {} for slot in slots}
    delivery = {slot: {} for slot in slots}
    invalid, delivered = Counter(), Counter()
    absent = {"recall": 0.0, "decisive_fact_correct": False, "passed": False}
    for row in trials:
        key = row["case"], row["repeat"]
        stages = row["stages"]
        for slot, successor in zip(slots, (*slots[1:], "final")):
            if slot == "extract" and "worker_1" in stages:
                # Both readers must finish before the verifier receives a merged packet.
                if "merged_context_score" in row:
                    attempt = {"status": "completed", "output": {"context_score": row["merged_context_score"]}}
                else:
                    attempt = {"status": row["status"]}
            else:
                attempt = stages[slot][-1] if stages[slot] else {}
            if slot == "extract" and "reviewer" in stages:
                successor = "reviewer"
            receipt = stages[successor][-1] if stages[successor] else {}
            if attempt.get("status") == "invalid_output":
                invalid[slot] += 1
                estimates[slot][key] = absent
            elif attempt.get("status") == "completed":
                score = attempt["output"]["context_score"]
                packets[slot][key] = score
                estimates[slot][key] = score
            if key in packets[slot] and receipt.get("status") in RECEIVED_STATUSES:
                delivered[slot] += 1
                delivery[slot][key] = packets[slot][key]
            elif row["status"] == "invalid_output":
                delivery[slot][key] = absent

    summary = {}
    for slot in slots:
        scores = list(estimates[slot].values())
        valid = list(packets[slot].values())
        sent = list(delivery[slot].values())
        recall_total = sum(score["recall"] for score in sent)
        missing = planned - len(sent)
        precisions = [score["precision"] for score in valid if score["precision"] is not None]
        summary[slot] = {
            "planned": planned, "scored": len(scores), "valid": len(valid), "invalid": invalid[slot],
            "delivered": delivered[slot], "passed": sum(score["passed"] for score in scores),
            "decisive_fact_correct": sum(score["decisive_fact_correct"] for score in scores),
            "mean_recall": fmean(score["recall"] for score in scores) if scores else None,
            "mean_precision": fmean(precisions) if precisions else None,
            "unsupported_claims": sum(len(score["unsupported_claims"]) for score in valid),
            "mean_context_bytes": fmean(score["context_bytes"] for score in valid) if valid else None,
            "assignment_delivery": {
                "scored": len(sent), "missing": missing, "confirmed": delivered[slot],
                "scored_no_packet": len(sent) - delivered[slot],
                "mean_recall": fmean(score["recall"] for score in sent) if sent else None,
                "decisive_fact_correct": sum(score["decisive_fact_correct"] for score in sent),
                "planned_recall_bounds": {"lower": recall_total / planned, "upper": (recall_total + missing) / planned}
                if planned else None,
            },
        }

    first, last = packets[slots[0]], packets[slots[-1]]
    action_context = {label: {"correct": 0, "incorrect": 0, "unavailable": 0}
                      for label in ("complete", "incomplete")}
    for key, score in last.items():
        label = "complete" if score["passed"] else "incomplete"
        action = actions.get(key)
        result = "unavailable" if action is None else "correct" if action else "incorrect"
        action_context[label][result] += 1
    result = {
        "passes": summary,
        "fact_transitions": fact_transitions(first, last) if len(slots) > 1 else None,
        "final_action_by_context": action_context,
    }
    if len(slots) > 2:
        result["adjacent_transitions"] = {
            f"{start}_to_{end}": fact_transitions(packets[start], packets[end])
            for start, end in zip(slots, slots[1:])
        }
    return result, estimates, delivery

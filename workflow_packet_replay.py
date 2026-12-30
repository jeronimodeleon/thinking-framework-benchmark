"""Replay received packets with a controlling-fact edit and a sham edit."""

from collections import Counter
from random import Random

from model_api import render_input
from workflow_context import CONTEXT_BYTE_LIMIT, context_bytes, decode_context, fact_key, source_facts
from workflow_pilot import as_claims, packet_reference, score_packet_decision
from workflow_runtime import RECEIVED_STATUSES, decode_answer, resolved_models


def packet_edits(case, packet):
    """Hold all non-target facts fixed and retain the original packet as the baseline."""
    spec = case["context_spec"]
    required = set(map(fact_key, spec["required"]))
    target = fact_key(spec["decisive"])
    expected = {**spec["decisive"], "value": source_facts(case)[target]}
    positions = [index for index, item in enumerate(packet) if fact_key(item) == target]
    irrelevant = [index for index, item in enumerate(packet) if fact_key(item) not in required]
    omit = len(positions) == 1 and packet[positions[0]] == expected

    def drop(indices):
        return [item for index, item in enumerate(packet) if index not in indices]

    def insert(remaining, claim):
        return sorted([*remaining, claim], key=lambda item: (*fact_key(item), item["value"]))

    def fits(claims):
        return len(claims) <= spec["max_claims"] and context_bytes(claims) <= CONTEXT_BYTE_LIMIT

    edited = drop(positions) if omit else insert(drop(positions), expected)
    if not fits(edited):
        return None
    if omit:
        candidates = [drop([index]) for index in irrelevant]
    elif not positions:
        present = set(map(fact_key, packet))
        candidates = [
            insert(packet, item) for item in as_claims(case["evidence"])
            if fact_key(item) not in (required | present)
        ]
    elif len(positions) == 1:
        candidates = [
            insert(drop([index]), {
                **packet[index], "value": "unrecorded" if packet[index]["value"] == "unknown" else "unknown",
            })
            for index in irrelevant
        ]
    else:
        candidates = []
    sham = min((items for items in candidates if fits(items)),
               key=lambda items: abs(context_bytes(items) - context_bytes(edited)), default=None)
    packets = {"original": packet, "fact_edit": edited}
    if sham is not None:
        packets["sham"] = sham
    return packets, "omit" if omit else "restore"


def plan_packet_replay(run, trials, stage, identify):
    contexts, exclusions = [], []
    for row, case, result in trials:
        if "policy" not in case.get("context_spec", {}):
            continue
        attempts = result.get("stages", {}).get(stage, [])
        if not attempts or attempts[-1]["status"] not in RECEIVED_STATUSES:
            exclusions.append({**row, "reason": "received_request_unavailable"})
            continue
        attempt = attempts[-1]
        original = attempt["request"]
        if stage == "final" and (original["evidence"] or original["handoffs"]):
            exclusions.append({**row, "reason": "unexpected_final_inputs"})
            continue
        edit = packet_edits(case, original["context"])
        if edit is None:
            exclusions.append({**row, "reason": "restored_packet_exceeds_budget"})
            continue
        packets, operation = edit
        contexts.append({
            **row, "id": identify(row), "operation": operation,
            "target": case["context_spec"]["decisive"], "schema": attempt["schema"],
            "original_resolved_model": (attempt.get("provider") or {}).get("model"),
            "requests": {label: {**original, "context": packet} for label, packet in packets.items()},
            "expected": {label: packet_reference(case, packet) for label, packet in packets.items()}
            if stage == "final" else None,
            "packet_bytes": {label: context_bytes(packet) for label, packet in packets.items()},
        })
    if not contexts and not exclusions:
        raise ValueError("Packet replay requires a run with context-pilot policies.")

    seed = run["plan"]["seed"]
    rng = Random(seed)
    blocks = list(contexts)
    rng.shuffle(blocks)
    schedule = []
    for row in blocks:
        labels = list(row["requests"])
        rng.shuffle(labels)
        schedule.extend({"context": row["id"], "treatment": label} for label in labels)
    unique = {render_input([request, row["schema"]])
              for row in contexts for request in row["requests"].values()}
    return {
        "seed": seed, "packet_stage": stage, "note_source": "received_packet",
        "candidate_calls": len(schedule), "unique_inputs": len(unique),
        "sham_contexts": sum("sham" in row["requests"] for row in contexts),
        "contexts": contexts, "exclusions": exclusions, "schedule": schedule,
    }


def decode_packet_replay(stage, case, request, properties, reply):
    if stage == "verify":
        output = decode_context(case, reply)
        return {**output, "passed": output["context_score"]["decisive_fact_correct"]}
    output = decode_answer(reply, properties)
    score = score_packet_decision(case, request["context"], output)
    return {**output, "packet_decision": score, "passed": score["passed"]}


def summarize_packet_replay(plan, observed):
    comparisons = []
    for context in plan["contexts"]:
        attempts = {label: observed.get((context["id"], label)) for label in context["requests"]}
        if not all(attempts[label] for label in ("original", "fact_edit")):
            continue

        def outcome(label):
            attempt = attempts.get(label)
            return attempt.get("output", {"passed": False}) if attempt else None

        original, edited, sham = (outcome(label) for label in ("original", "fact_edit", "sham"))
        models = resolved_models([attempt for attempt in attempts.values() if attempt])
        original_model = context["original_resolved_model"]
        known = set(models["models"]) | ({original_model} if original_model else set())
        same_model = False if len(known) > 1 else (True if original_model and not models["unknown"] else None)
        row = {
            "context": context["id"], "case": context["case"], "condition": context["condition"],
            "repeat": context["repeat"], "operation": context["operation"],
            "resolved_models_match": same_model,
            "original_passed": original["passed"], "fact_edit_passed": edited["passed"],
            "sham_passed": sham["passed"] if sham is not None else None,
        }
        if plan["packet_stage"] == "final":
            expected = context["expected"]
            row.update(
                expected_decision_change=expected["original"]["decision"] != expected["fact_edit"]["decision"],
                decision_changed=original["decision"] != edited["decision"]
                if "decision" in original and "decision" in edited else None,
                sham_decision_changed=original["decision"] != sham["decision"]
                if sham and "decision" in original and "decision" in sham else None,
            )
        comparisons.append(row)
    summary = {
        "planned_contexts": len(plan["contexts"]) + len(plan["exclusions"]),
        "eligible_contexts": len(plan["contexts"]),
        "unique_inputs": plan["unique_inputs"],
        "completed_pairs": len(comparisons),
        "completed_shams": sum(item["sham_passed"] is not None for item in comparisons),
        "mismatched_resolved_model_pairs": sum(item["resolved_models_match"] is False for item in comparisons),
        "unknown_resolved_model_pairs": sum(item["resolved_models_match"] is None for item in comparisons),
        "exclusions": dict(Counter(row["reason"] for row in plan["exclusions"])),
        "pairs": comparisons,
    }
    for operation in ("omit", "restore"):
        rows = [item for item in comparisons if item["operation"] == operation]
        summary[operation] = {
            "pairs": len(rows),
            "fact_edit_passed": sum(row["fact_edit_passed"] for row in rows),
            "original_passed": sum(row["original_passed"] for row in rows),
            "passed_both": sum(row["original_passed"] and row["fact_edit_passed"] for row in rows),
        }
    if plan["packet_stage"] == "final":
        summary["by_expected_behavior"] = {}
        for behavior, change in (("change", True), ("stable", False)):
            rows = [row for row in comparisons if row["expected_decision_change"] == change]
            summary["by_expected_behavior"][behavior] = {
                "pairs": len(rows),
                "valid_decisions": sum(row["decision_changed"] is not None for row in rows),
                "observed_changes": sum(row["decision_changed"] is True for row in rows),
                "passed_both": sum(row["original_passed"] and row["fact_edit_passed"] for row in rows),
            }
        summary["sham_decision_changes"] = sum(row["sham_decision_changed"] is True for row in comparisons)
    return summary

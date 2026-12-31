"""Assess the final decision rule on controlled, source-grounded evidence packets."""

from collections import Counter, defaultdict
from copy import deepcopy

from workflow_context import decode_context, fact_key, reference_claims, source_facts
from workflow_pilot import VERIFICATION, packet_reference


EDITS = ("complete", "changed", "missing", "irrelevant_removed")


def receiver_cases(cases, probes, *, include_unknown=False):
    """Vary one controlling value or delete one field from a common source."""
    groups = defaultdict(dict)
    for case in cases.values():
        groups[case["base_case"]][case["id"]] = case
    output = {}
    for family, variants in groups.items():
        spec = probes[family]
        anchor = variants[spec["anchor"]]
        other, = (case for case in variants.values() if case != anchor)
        needed = (spec["source"], spec["required"])
        extra = (spec["source"], spec["irrelevant"])
        required = reference_claims(anchor)
        keys = set(map(fact_key, required))
        if (needed not in keys or needed == fact_key(anchor["context_spec"]["decisive"])
                or extra in keys or anchor["outcome"]["decision"] == VERIFICATION):
            raise ValueError(f"Invalid receiver controls for {family}.")
        filler = {"source": extra[0], "field": extra[1], "value": source_facts(anchor)[extra]}
        full = required + [filler]
        packets = {
            "complete": full,
            "changed": reference_claims(other) + [filler],
            "missing": [claim for claim in full if fact_key(claim) != needed],
            "irrelevant_removed": required,
        }
        if include_unknown:
            packets["explicit_unknown"] = [
                {**c, "value": "unknown"} if fact_key(c) == needed else c for c in full
            ]
        for label, claims in packets.items():
            case = deepcopy(other if label == "changed" else anchor)
            packet = decode_context(case, {"claims": claims})["claims"]
            expected = packet_reference(case, packet)
            target = VERIFICATION if label in ("missing", "explicit_unknown") else case["outcome"]["decision"]
            if expected["decision"] != target:
                raise ValueError(f"Packet violates the expected policy for {family} {label}.")
            case["outcome"].update(expected)
            case.update(id=f"{family}-{label}", workflow="receiver", edit=label, packet=packet)
            output[case["id"]] = case
    return output


def receiver_summary(plan, results):
    """Require correct actions and exact finding sets on both sides of each edit."""
    edits = plan["receiver_edits"]
    families = plan["case_families"]
    groups = defaultdict(dict)
    counts = {edit: Counter(planned=n * plan["repeats"], scored=0, correct=0, deferred=0)
              for edit, n in Counter(edits.values()).items()}
    for trial in results:
        if "objective" not in trial:
            continue
        case = trial["case"]
        edit = edits[case]
        obj = trial["objective"]
        correct = obj.get("decision_correct", False) and obj.get("findings_exact_match", True)
        counts[edit].update(scored=1, correct=int(correct), deferred=int(trial.get("decision") == VERIFICATION))
        groups[families[case], trial["repeat"]][edit] = correct

    def paired(labels):
        complete = [group for group in groups.values() if all(label in group for label in labels)]
        return {"scored": len(complete), "correct": sum(all(group[k] for k in labels) for group in complete)}

    summary = {
        "by_input": counts,
        "planned_groups": len(set(families.values())) * plan["repeats"],
        "all_four": paired(EDITS),
        "with_complete": {edit: paired(("complete", edit)) for edit in EDITS[1:]},
        "both_deletions": paired(("missing", "irrelevant_removed")),
    }
    if "explicit_unknown" in counts:
        matched = [g for g in groups.values() if "missing" in g and "explicit_unknown" in g]
        summary["omission_vs_unknown"] = {
            "matched": len(matched),
            "only_explicit_correct": sum(g["explicit_unknown"] and not g["missing"] for g in matched),
            "only_omission_correct": sum(g["missing"] and not g["explicit_unknown"] for g in matched),
            "both_correct": sum(g["missing"] and g["explicit_unknown"] for g in matched),
            "neither_correct": sum(not g["missing"] and not g["explicit_unknown"] for g in matched),
        }
    return summary

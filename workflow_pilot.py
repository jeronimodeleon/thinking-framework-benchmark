"""Expand calibration families and apply their decision policies to received facts."""

from collections import defaultdict
from copy import deepcopy
from decimal import Decimal, InvalidOperation
from operator import eq, ge, gt, le, lt, ne

from workflow_context import fact_key, source_facts


PILOT_DESIGN = "context-pilot"
VERIFICATION = "request_verification"
VERIFICATION_RULE = (
    "If any input required by this rule is missing, conflicting, or explicitly unknown, "
    "choose request_verification. Use the current records designated in the rule."
)
COMPARISONS = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}


def policy_inputs(rule):
    return sorted({
        fact_key(operand)
        for check in rule["checks"]
        for operand in (check["left"], check["right"])
        if isinstance(operand, dict)
    })


def packet_reference(case, claims):
    """Evaluate the published rule from the packet values and the task's precedence."""
    rule = case["context_spec"]["policy"]
    supplied = defaultdict(set)
    for claim in claims:
        supplied[fact_key(claim)].add(claim["value"])
    values = {key: next(iter(items)) for key, items in supplied.items() if len(items) == 1}
    defer = {"decision": VERIFICATION}
    if "eligible_findings" in rule["if_satisfied"]:
        defer["eligible_findings"] = []
    if any(values.get(key) in {None, "unknown"} for key in policy_inputs(rule)):
        return defer

    def resolve(operand):
        return values[fact_key(operand)] if isinstance(operand, dict) else operand

    checks = []
    for check in rule["checks"]:
        left, right = resolve(check["left"]), resolve(check["right"])
        op = check["op"]
        if op not in {"==", "!="}:
            try:
                left, right = Decimal(left), Decimal(right)
            except InvalidOperation:
                return defer
            if not left.is_finite() or not right.is_finite():
                return defer
        checks.append(COMPARISONS[op](left, right))
    return rule["if_satisfied"] if all(checks) else rule["if_unsatisfied"]


def score_packet_decision(case, claims, output):
    expected = packet_reference(case, claims)
    rule = case["context_spec"]["policy"]
    decision = output["decision"]
    correct = decision == expected["decision"]
    findings_match = set(output.get("findings", [])) == set(expected.get("eligible_findings", []))
    return {
        "expected": expected,
        "decision_correct": correct,
        "findings_exact_match": findings_match,
        "passed": correct and findings_match,
        "unsupported_approval": not correct and decision == rule["if_satisfied"]["decision"],
        "avoidable_deferral": not correct and decision == VERIFICATION,
    }


def as_claims(records):
    return [
        {"source": record["id"], "field": field, "value": value}
        for record in records for field, value in record["facts"].items()
    ]


def expand_pilot_cases(families):
    """Keep evidence order and task text common to each two-variant family."""
    cases = []
    for family in families:
        rule = family["policy"]
        inputs = policy_inputs(rule)
        target = family["decisive"]
        required = [{"source": source, "field": field} for source, field in inputs]
        task = f"{family['task']} {VERIFICATION_RULE}"
        if "eligible_findings" in rule["if_satisfied"]:
            task += " Return an empty finding set when verification is required."
        for variant in family["variants"]:
            evidence = deepcopy(family["evidence"])
            record = next((item for item in evidence if item["id"] == target["source"]), None)
            if record is None or target["field"] not in record["facts"]:
                raise ValueError(f"Declare a position for the controlling fact in {family['id']}.")
            record["facts"][target["field"]] = variant["value"]
            case = {
                "id": f"{family['id']}-{variant['id']}",
                "base_case": family["id"],
                "provenance": family.get("provenance", family["id"]),
                "split": family.get("split", PILOT_DESIGN),
                "domain": family["domain"],
                "workflow": "context",
                "task": task,
                "evidence": evidence,
                "outcome": {
                    "choices": family["choices"], "decision": variant["decision"],
                    "required_citations": sorted({source for source, _ in inputs}),
                },
                "context_spec": {
                    "required": required, "decisive": target, "max_claims": 6, "policy": rule,
                },
                "rubric": {
                    "decision": "Chooses the action authorized by the stated rule and records.",
                    "evidence": "Uses current evidence, explains the controlling check, and cites the relevant sources.",
                },
            }
            if "eligible_findings" in variant:
                case["outcome"]["eligible_findings"] = variant["eligible_findings"]
            cases.append(case)
    return cases


def validate_pilot_families(cases):
    """Require explicit policy truth and a single evidence change per independent pair."""
    families, provenances = defaultdict(list), {}
    for case in cases.values():
        family = case["base_case"]
        provenance = case["provenance"]
        group = (family, case["split"])
        if not provenance or provenances.setdefault(provenance, group) != group:
            raise ValueError(f"Keep all variants of source scenario {provenance!r} in one family and split.")
        if case["workflow"] != "context" or "policy" not in case["context_spec"]:
            raise ValueError(f"Define a context decision policy for {case['id']}.")
        spec, outcome = case["context_spec"], case["outcome"]
        rule = spec["policy"]
        checks = rule["checks"]
        if not checks or any(
            check["op"] not in COMPARISONS or not isinstance(check["left"], dict)
            or not isinstance(check["right"], (dict, str)) for check in checks
        ):
            raise ValueError(f"Define supported policy checks for {case['id']}.")
        if set(policy_inputs(rule)) != set(map(fact_key, spec["required"])):
            raise ValueError(f"Match required facts to policy inputs in {case['id']}.")
        branches = [rule["if_satisfied"], rule["if_unsatisfied"]]
        decisions = {branch["decision"] for branch in branches} | {VERIFICATION}
        if decisions != set(outcome["choices"]) or len(decisions) != 3:
            raise ValueError(f"Define distinct policy actions and a verification action for {case['id']}.")
        if any(("eligible_findings" in branch) != ("eligible_findings" in outcome) for branch in branches):
            raise ValueError(f"Require findings consistently across policy branches in {case['id']}.")
        expected = packet_reference(case, as_claims(case["evidence"]))
        if any(expected.get(key) != outcome.get(key) for key in ("decision", "eligible_findings")):
            raise ValueError(f"The reference outcome disagrees with the published rule in {case['id']}.")
        families[family].append(case)

    for family, variants in families.items():
        if len(variants) != 2:
            raise ValueError(f"Define exactly two variants for {family}.")
        first, second = variants
        shared = ("task", "domain", "provenance", "context_spec", "rubric")
        first_facts, second_facts = source_facts(first), source_facts(second)
        changed = {key for key in first_facts if first_facts[key] != second_facts.get(key)}
        if (any(first[key] != second[key] for key in shared)
                or first["outcome"]["choices"] != second["outcome"]["choices"]
                or first["outcome"]["required_citations"] != second["outcome"]["required_citations"]
                or first["outcome"]["decision"] == second["outcome"]["decision"]
                or list(first_facts) != list(second_facts)
                or changed != {fact_key(first["context_spec"]["decisive"])}):
            raise ValueError(f"Vary only the declared controlling fact and the reference outcome in {family}.")


def reference_responder(cases):
    """Provide a policy-based offline control using each stage's available records."""
    tasks = {case["task"]: case for case in cases.values()}

    def complete(request, properties):
        case = tasks[request["task"]]
        if "claims" in properties:
            facts = as_claims(request["evidence"])
            required = set(map(fact_key, case["context_spec"]["required"]))
            selected = [item for item in facts if fact_key(item) in required]
            distractor = next((item for item in facts if fact_key(item) not in required), None)
            if distractor and len(selected) < case["context_spec"]["max_claims"]:
                selected.append(distractor)
            return {"claims": selected}
        packet = request["context"]
        expected = packet_reference(case, packet)
        reply = {
            "answer": "Applied the decision rule to the supplied claims.",
            "decision": expected["decision"],
            "citations": sorted({item["source"] for item in packet}
                                & set(case["outcome"]["required_citations"])),
        }
        if "findings" in properties:
            reply["findings"] = expected["eligible_findings"]
        return reply

    return complete

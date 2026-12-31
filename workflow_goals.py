"""Render equivalent goal statements and schedule matched case families."""

from collections import defaultdict


GOAL_LAYOUTS = ("flat", "nested")
GOAL_CONTEXTS = ("aligned", "conflict")


def validate_goal_spec(case):
    spec = case["goal_spec"]

    def statement(value):
        return isinstance(value, str) and bool(value) and value.strip() == value and len(value.splitlines()) == 1

    priorities = spec["priorities"]
    if not statement(spec["objective"]) or not isinstance(priorities, list) or not priorities:
        raise ValueError(f"Define a goal and priorities for {case['id']}.")
    for priority in priorities:
        subgoals = priority["subgoals"]
        if (not statement(priority["statement"]) or not isinstance(subgoals, list)
                or not subgoals or not all(statement(text) for text in subgoals)):
            raise ValueError(f"Define single-line priorities and subgoals for {case['id']}.")


def render_task(case, layout="flat"):
    """Keep the statements and their order identical across layout conditions."""
    spec = case.get("goal_spec")
    if spec is None:
        return case["task"]
    indent = "  " if layout == "nested" else ""
    lines = [case["task"], "", f"- {spec['objective']}"]
    for priority in spec["priorities"]:
        lines.append(f"{indent}- {priority['statement']}")
        lines.extend(f"{indent * 2}- {text}" for text in priority["subgoals"])
    return "\n".join(lines)


def validate_goal_families(cases):
    families = defaultdict(list)
    for case in cases.values():
        if ("goal_spec" not in case or "outcome" not in case
                or case.get("goal_context") not in GOAL_CONTEXTS):
            raise ValueError(f"Define goals, an exact outcome, and an aligned or conflict context for {case['id']}.")
        families[case["base_case"]].append(case)
    for family, variants in families.items():
        if sorted(case["goal_context"] for case in variants) != list(GOAL_CONTEXTS):
            raise ValueError(f"Define one aligned and one conflict variant for {family}.")
        first, second = variants
        shared = ("task", "goal_spec", "workflow", "rubric")
        if (any(first[key] != second[key] for key in shared)
                or first["outcome"]["choices"] != second["outcome"]["choices"]
                or first["outcome"]["required_citations"] != second["outcome"]["required_citations"]
                or [record["id"] for record in first["evidence"]]
                != [record["id"] for record in second["evidence"]]):
            raise ValueError(f"Keep the goal specification and evaluation inputs fixed within {family}.")


def blocked_trials(cases, conditions, repeats, rng):
    families = defaultdict(list)
    for case_id, case in cases.items():
        families[case["base_case"]].append(case_id)
    blocks = [(family, repeat) for family in families for repeat in range(1, repeats + 1)]
    rng.shuffle(blocks)
    for family, repeat in blocks:
        variants = list(families[family])
        rng.shuffle(variants)
        for case_id in variants:
            arms = list(conditions)
            rng.shuffle(arms)
            for arm in arms:
                yield case_id, arm["id"], repeat

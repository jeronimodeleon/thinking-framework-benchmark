"""Plan guide contrasts and estimate matched effects by case family."""

from collections import defaultdict
from statistics import fmean

from benchmark import GENERIC
from workflow_context import CONTEXT_PASSES, summarize_context_stages
from workflow_goals import GOAL_CONTEXTS, GOAL_LAYOUTS


def goal_comparison_plan(conditions):
    arms = {(row["goal_layout"], row["guide_policy"]): row["id"] for row in conditions}
    expected = {(layout, guide) for layout in GOAL_LAYOUTS for guide in ("generic", "pair")}
    if len(conditions) != len(expected) or arms.keys() != expected or len(set(arms.values())) != len(arms):
        raise ValueError("The goal layout design needs one arm for each layout and guide policy.")
    flat_generic, flat_pair = arms["flat", "generic"], arms["flat", "pair"]
    nested_generic, nested_pair = arms["nested", "generic"], arms["nested", "pair"]
    return [
        {"comparison": "goal_layout", "primary": True, "terms": {nested_generic: 1, flat_generic: -1}},
        {"comparison": "goal_guide_lift", "layout": "flat", "terms": {flat_pair: 1, flat_generic: -1}},
        {"comparison": "goal_guide_lift", "layout": "nested", "terms": {nested_pair: 1, nested_generic: -1}},
        {"comparison": "goal_layout_interaction", "terms": {
            nested_pair: 1, nested_generic: -1, flat_pair: -1, flat_generic: 1,
        }},
    ]


def comparison_plan(conditions):
    if any("goal_layout" in row for row in conditions):
        return goal_comparison_plan(conditions)
    arms, joint = {}, {}
    for row in conditions:
        left, right = row["guides"]
        if len(left) == len(right) == 1:
            arms[left[0], right[0]] = row["id"]
        elif len(left) == 2 and not right:
            joint[tuple(left)] = row["id"]
    baseline = arms[(GENERIC, GENERIC)]
    contrasts = []
    pairs = set()
    for (first, second), arm in arms.items():
        if first == second:
            continue
        if GENERIC in (first, second):
            contrasts.append({"comparison": "single_placement", "terms": {arm: 1, baseline: -1}})
            continue
        early, late = arms[(first, GENERIC)], arms[(GENERIC, second)]
        for other in (early, late, baseline):
            contrasts.append({"comparison": "pair_gain", "terms": {arm: 1, other: -1}})
        for guide in (first, second):
            repeat = arms.get((guide, guide))
            if repeat:
                contrasts.append({"comparison": "pair_vs_repeat", "terms": {arm: 1, repeat: -1}})
        contrasts.append({"comparison": "interaction", "terms": {arm: 1, early: -1, late: -1, baseline: 1}})

        pair = frozenset((first, second))
        if pair in pairs:
            continue
        pairs.add(pair)
        reverse = arms[(second, first)]
        contrasts.append({"comparison": "stage_assignment", "terms": {arm: 1, reverse: -1}})
        if (first, second) in joint and (second, first) in joint:
            joint_first, joint_second = joint[(first, second)], joint[(second, first)]
            contrasts.append({"comparison": "display_order", "terms": {joint_first: 1, joint_second: -1}})
            contrasts.append({"comparison": "staged_vs_joint", "terms": {
                arm: 0.5, reverse: 0.5, joint_first: -0.5, joint_second: -0.5,
            }})
    return contrasts


def matched_effect(terms, scores, families, repeats):
    matched = set.intersection(*(set(scores[arm]) for arm in terms))
    by_case = defaultdict(list)
    for key in sorted(matched):
        case, _ = key
        by_case[case].append(sum(weight * scores[arm][key] for arm, weight in terms.items()))
    by_family = defaultdict(list)
    for case, deltas in by_case.items():
        by_family[families[case]].append(fmean(deltas))
    family_means = {family: fmean(deltas) for family, deltas in by_family.items()}
    return {
        "planned_trials": len(families) * repeats,
        "planned_base_cases": len(set(families.values())),
        "matched_trials": len(matched),
        "base_cases": len(family_means),
        "delta": fmean(family_means.values()) if family_means else None,
        "by_base_case": family_means,
    }


def trial_key(row):
    return row["case"], row["condition"], row["repeat"]


def score_findings(reported, reference):
    selected, eligible = set(reported), set(reference)
    correct = len(selected & eligible)
    return {
        "precision": correct / len(selected) if selected else None,
        "recall": correct / len(eligible) if eligible else None,
        "extra_ids": sorted(selected - eligible),
        "missing_ids": sorted(eligible - selected),
        "exact_match": selected == eligible,
    }


def variant_scores(scores, variants, repeats):
    paired = {}
    known_failures = set()
    for family, cases in variants.items():
        for repeat in range(1, repeats + 1):
            outcomes = [scores.get((case, repeat)) for case in cases]
            if None not in outcomes:
                paired[family, repeat] = all(outcomes)
            elif False in outcomes:
                known_failures.add((family, repeat))
    return paired, known_failures


def planned_variant_bounds(terms, scores, known_failures, families, repeats):
    """Bound an equal-family contrast over all planned variant groups."""
    count = len(families) * repeats
    if not count:
        return None
    lower = upper = 0
    for family in families:
        for repeat in range(1, repeats + 1):
            key = family, repeat
            for arm, weight in terms.items():
                score = scores[arm].get(key)
                if score is None and key not in known_failures[arm]:
                    lower += min(0, weight)
                    upper += max(0, weight)
                else:
                    contribution = weight * bool(score)
                    lower += contribution
                    upper += contribution
    return {"lower": lower / count, "upper": upper / count}


def summarize_goal_contexts(contexts, trials, actions, repeats):
    summary = {}
    for context in GOAL_CONTEXTS:
        cases = {case for case, label in contexts.items() if label == context}
        observed = [score for (case, _), score in actions.items() if case in cases]
        decisions = [row["goal_diagnostics"] for row in trials
                     if row["case"] in cases and "goal_diagnostics" in row]
        summary[context] = {
            "planned": len(cases) * repeats, "scored": len(observed), "correct": sum(observed),
            "valid_decisions": len(decisions),
            "constraint_violations": sum(item["constraint_violation"] for item in decisions),
            "avoidable_deferrals": sum(item["avoidable_deferral"] for item in decisions),
        }
    return summary


def summarize_trials(plan, results):
    families = plan["case_families"]
    outcome_families = {case: families[case] for case in plan["objective_cases"]}
    by_family = defaultdict(list)
    for case, family in outcome_families.items():
        by_family[family].append(case)
    variants = {family: cases for family, cases in by_family.items() if len(cases) > 1}
    variant_families = {family: family for family in variants}
    goal_contexts = plan.get("goal_contexts")
    context_study = plan.get("context_study")
    groups = {condition["id"]: [] for condition in plan["conditions"]}
    for row in results:
        groups[row["condition"]].append(row)

    summaries, grades, outcomes, joint_success, known_failures = [], {}, {}, {}, {}
    action_scores, context_scores = {}, {}
    repeats = plan["repeats"]
    for condition, trials in groups.items():
        grades[condition] = {(row["case"], row["repeat"]): row["grade"]["score"]
                             for row in trials if "grade" in row}
        outcomes[condition] = {(row["case"], row["repeat"]): row["objective"]["passed"]
                               for row in trials if "objective" in row}
        actions = {
            (row["case"], row["repeat"]): row["objective"].get("decision_correct", False)
            and row["objective"].get("findings_exact_match", True)
            for row in trials if "objective" in row
        }
        action_scores[condition] = actions
        joint_success[condition], known_failures[condition] = variant_scores(actions, variants, repeats)
        scores = grades[condition].values()
        objective = outcomes[condition].values()
        paired_variants = joint_success[condition].values()
        routes = [row["route_correct"] for row in trials if row["route_correct"] is not None]
        summary = {
            "condition": condition, "planned_trials": len(families) * plan["repeats"],
            "trials": len(trials), "completed": sum(row["status"] == "completed" for row in trials),
            "unstarted_trials": len(families) * plan["repeats"] - len(trials),
            "in_progress_trials": sum(row["status"] == "in_progress" for row in trials),
            "invalid_outputs": sum(row["status"] == "invalid_output" for row in trials),
            "candidate_request_errors": sum(row["status"] == "request_error" for row in trials),
            "judge_errors": sum("judge_error" in row for row in trials),
            "judge_request_errors": sum("judge_request_error" in row for row in trials),
            "judged": len(scores), "mean_judge_score": fmean(scores) if scores else None,
            "planned_objective_trials": len(outcome_families) * plan["repeats"],
            "objective_trials": len(objective), "objective_passed": sum(objective),
            "planned_variant_groups": len(variants) * plan["repeats"],
            "observed_variant_groups": len(paired_variants), "passed_variant_groups": sum(paired_variants),
            "route_checks": len(routes), "correct_routes": sum(routes),
        }
        if goal_contexts:
            summary["goal_contexts"] = summarize_goal_contexts(goal_contexts, trials, actions, repeats)
        if context_study:
            summary["context"], context_scores[condition] = summarize_context_stages(
                trials, actions, summary["planned_trials"],
            )
            summary["final_actions_scored"] = len(actions)
            summary["final_actions_correct"] = sum(actions.values())
        summaries.append(summary)

    contrasts, paired = [], []
    for contrast in plan["contrasts"]:
        terms = contrast["terms"]
        grade = matched_effect(terms, grades, families, plan["repeats"])
        objective = matched_effect(terms, outcomes, outcome_families, plan["repeats"])
        variant_joint = matched_effect(terms, joint_success, variant_families, plan["repeats"])
        if goal_contexts or context_study:
            variant_joint["planned_outcome_bounds"] = planned_variant_bounds(
                terms, joint_success, known_failures, variants, repeats,
            )
        result = {**contrast, "judge_score": grade, "objective_success": objective,
                  "paired_variant_success": variant_joint}
        if context_study:
            result["final_action_success"] = matched_effect(terms, action_scores, outcome_families, repeats)
            result["context"] = {}
            for slot in CONTEXT_PASSES:
                result["context"][slot] = {}
                for metric in ("recall", "decisive_fact_correct", "passed"):
                    values = {arm: {key: score[metric] for key, score in context_scores[arm][slot].items()}
                              for arm in terms}
                    result["context"][slot][metric] = matched_effect(terms, values, families, repeats)
        contrasts.append(result)
        if list(terms.values()) == [1, -1] and grade["matched_trials"]:
            left, right = terms
            paired.append({"left": left, "right": right, "matched_trials": grade["matched_trials"],
                           "judge_score_delta": grade["delta"]})
    return summaries, paired, contrasts

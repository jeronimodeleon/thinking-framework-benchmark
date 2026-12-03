"""Summarize matched runs and export source tables for a manuscript."""

from collections import defaultdict
import csv
from pathlib import Path
from random import Random
from shutil import copyfile
from statistics import fmean


def group_mean(values):
    by_case = defaultdict(list)
    for base_case, value in values:
        by_case[base_case].append(value)
    return fmean(fmean(group) for group in by_case.values())


def interval(cluster_means, draws=2000):
    if len(cluster_means) < 2:
        return None, None
    random = Random(1729)
    n = len(cluster_means)
    simulated = sorted(fmean(random.choices(cluster_means, k=n)) for _ in range(draws))
    return simulated[round(0.025 * (draws - 1))], simulated[round(0.975 * (draws - 1))]


def collect_matched(bundle):
    manifest, runs = bundle["manifest"], bundle["runs"]
    by_condition = {condition["id"]: {} for condition in manifest["conditions"]}
    if len(runs) != manifest["run_count"]:
        raise ValueError("The report requires a complete run bundle.")
    for run in runs:
        key = run["scenario_id"], run["repeat"]
        condition = by_condition[run["condition_id"]]
        if key in condition:
            raise ValueError(f"Duplicate trial {key!r} in {run['condition_id']}.")
        condition[key] = run

    matches = None
    for trials in by_condition.values():
        assignment = {
            key: (run["base_case"], run["event_seed"]) for key, run in trials.items()
        }
        if len(assignment) != manifest["case_count"] * manifest["repeats"]:
            raise ValueError("A condition has missing cases or repeats.")
        if matches is None:
            matches = assignment
        elif assignment != matches:
            raise ValueError("Conditions must share scenario, repeat, base case, and event seed.")
    return by_condition


def summarize_condition(condition, trials):
    by_scenario = defaultdict(list)
    for run in trials:
        by_scenario[run["scenario_id"]].append(run["outcome"]["pass"])
    trace_metrics = [run["trace_metrics"] for run in trials]
    revisions = [trace["action_revised"] for trace in trace_metrics if trace["action_revised"] is not None]
    costs = [trace["cost_usd"] for trace in trace_metrics]
    return {
        "condition": condition,
        "urgent_sla_rate": group_mean((run["base_case"], run["outcome"]["urgent_sla_rate"]) for run in trials),
        "trial_pass_rate": group_mean((run["base_case"], run["outcome"]["pass"]) for run in trials),
        "all_repeats_pass_rate": fmean(all(passes) for passes in by_scenario.values()),
        "constraint_violation_rate": group_mean((run["base_case"], run["outcome"]["constraint_violation"]) for run in trials),
        "invalid_reply_rate": group_mean((run["base_case"], run["status"] == "invalid_reply") for run in trials),
        "audit_read_rate": fmean(trace["audit_read"] for trace in trace_metrics),
        "action_revision_rate": fmean(revisions) if revisions else None,
        "mean_tool_calls": fmean(trace["tool_calls"] for trace in trace_metrics),
        "mean_model_calls": fmean(trace["model_calls"] for trace in trace_metrics),
        "mean_commit_minute": fmean(run["outcome"]["commit_minute"] for run in trials),
        "mean_staff_minutes": fmean(run["outcome"]["staff_minutes"] for run in trials),
        "mean_wall_seconds": fmean(trace["wall_seconds"] for trace in trace_metrics),
        "mean_cost_usd": fmean(costs) if all(cost is not None for cost in costs) else None,
    }


def compare(left_id, right_id, by_condition):
    if left_id not in by_condition or right_id not in by_condition:
        raise ValueError(f"Contrast requires two present conditions: {left_id!r} and {right_id!r}.")
    left, right = by_condition[left_id], by_condition[right_id]
    by_case = defaultdict(list)
    for key, run in left.items():
        delta = run["outcome"]["urgent_sla_rate"] - right[key]["outcome"]["urgent_sla_rate"]
        by_case[run["base_case"]].append(100 * delta)
    means = [fmean(by_case[case]) for case in sorted(by_case)]
    lower, upper = interval(means)
    return {
        "left": left_id,
        "right": right_id,
        "base_cases": len(means),
        "sla_difference_pp": fmean(means),
        "interval_low_pp": lower,
        "interval_high_pp": upper,
    }


def display_id(condition):
    return condition.replace("->", " → ").replace("joint:", "Joint ")


def make_report(bundle, extra_comparisons):
    manifest = bundle["manifest"]
    by_condition = collect_matched(bundle)
    rows = [summarize_condition(name, list(trials.values())) for name, trials in by_condition.items()]
    first, second = manifest["study"]["focal_pair"]
    pair = f"{first}->{second}"
    reverse = f"{second}->{first}"
    defaults = [(pair, reverse), (pair, f"{first}->generic"), (pair, f"generic->{second}")]
    comparisons = [p for p in defaults if all(name in by_condition for name in p)]
    comparisons.extend(tuple(pair) for pair in extra_comparisons)
    contrasts = [compare(left, right, by_condition) for left, right in dict.fromkeys(comparisons)]
    fingerprints = [
        f"- {name} SHA-256 {digest}" for name, digest in manifest["input_sha256"].items()
    ]
    lines = [
        "# Experimental log",
        "",
        f"Run purpose **{manifest['purpose']}**. Agent identifier {manifest['agent_id']}.",
        f"The {manifest['design']} design ran {manifest['run_count']} trajectories across "
        f"{manifest['case_count']} {manifest['split']} scenarios from {manifest['base_case_count']} base cases.",
        f"Each condition received {manifest['repeats']} repeat(s) per scenario. Schedule seed {manifest['seed']}.",
        "",
    ]
    if manifest["purpose"] == "verification":
        lines.extend(["These runs check the benchmark implementation. Use a completed model study for performance claims.", ""])
    lines.extend([
        "The primary outcome is the share of true urgent tickets served by their original deadline. "
        "Each base case receives equal weight after averaging its variants and repeats.",
        "The all-repeats pass rate gives each scenario equal weight.",
        "",
        "| Condition | Urgent SLA | Trial pass | All repeats pass | Constraint violations | Invalid replies | Mean tool reads | Mean staff minutes |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for row in rows:
        lines.append(
            f"| {display_id(row['condition'])} | {row['urgent_sla_rate']:.1%} | {row['trial_pass_rate']:.1%} | "
            f"{row['all_repeats_pass_rate']:.1%} | {row['constraint_violation_rate']:.1%} | "
            f"{row['invalid_reply_rate']:.1%} | {row['mean_tool_calls']:.2f} | {row['mean_staff_minutes']:.1f} |"
        )
    if contrasts:
        lines.extend([
            "",
            "## Paired comparisons",
            "",
            "Effects are the left condition minus the right condition in percentage points of urgent SLA. "
            "Intervals resample base cases, keeping their variants and repeats together.",
            "",
            "| Left | Right | Difference | 95% bootstrap interval | Base cases |",
            "| --- | --- | ---: | ---: | ---: |",
        ])
        for row in contrasts:
            low, high = row["interval_low_pp"], row["interval_high_pp"]
            bounds = "—" if low is None else f"[{low:+.2f}, {high:+.2f}]"
            lines.append(f"| {display_id(row['left'])} | {display_id(row['right'])} | "
                         f"{row['sla_difference_pp']:+.2f} | {bounds} | {row['base_cases']} |")
    lines.extend(["", "## Input fingerprints", "", *fingerprints, ""])
    return "\n".join(lines), rows, contrasts


def write_csv(destination, rows):
    if rows:
        with destination.open("x", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def write_paper_materials(directory: Path, idea: Path, markdown, rows, contrasts):
    directory.mkdir(parents=True, exist_ok=False)
    copyfile(idea, directory / "idea_sparse.md")
    (directory / "experimental_log.md").write_text(markdown, encoding="utf-8")
    write_csv(directory / "condition_summary.csv", rows)
    write_csv(directory / "paired_contrasts.csv", contrasts)

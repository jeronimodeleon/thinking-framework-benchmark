"""Compare model configurations under matched sequences of upstream reasoning guides."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import re

from benchmark import DEFAULT_SEED, GENERIC, ROOT
from model_api import make_client
from model_pilot_cost import ROLES, forecast, usage_cost, validate_settings
from workflow_analysis import summarize_trials, trial_key
from workflow_eval import RUN_SOURCES, run_case, stage_slots, study_inputs
from workflow_goals import blocked_trials
from workflow_pilot import PILOT_DESIGN, reference_responder
from workflow_runtime import checkpointer, locked_artifact, resolved_models, utc_now, write_artifact


DEFAULT_CONFIG = ROOT / "data" / "model_pilot.json"
CORE = {
    "generic_2": [GENERIC, GENERIC],
    "fp_inversion": ["first_principles", "inversion"],
}
EXPANDED = {
    **CORE,
    "generic_1": [GENERIC],
    "fp": ["first_principles"],
    "fp_generic": ["first_principles", GENERIC],
    "generic_inversion": [GENERIC, "inversion"],
    "inversion_fp": ["inversion", "first_principles"],
    "fp_sensitivity": ["first_principles", "sensitivity_analysis"],
    "ach_bayes": ["ach", "bayesian_updating"],
    "generic_3": [GENERIC] * 3,
    "fp_inversion_generic": [*CORE["fp_inversion"], GENERIC],
    "fp_inversion_sensitivity": [*CORE["fp_inversion"], "sensitivity_analysis"],
    "fp_sensitivity_inversion": ["first_principles", "sensitivity_analysis", "inversion"],
}
SUITES = {"core": CORE, "expanded": EXPANDED}
SOURCES = (*RUN_SOURCES, "model_pilot.py", "model_pilot_cost.py")


def contrasts(chains):
    """Estimate guide effects within configurations and the change in their performance gap."""
    def difference(name, left, right, **labels):
        return {"comparison": name, "terms": {left: 1, right: -1}, **labels}

    yield difference("small_guided_vs_frontier_generic", "small:fp_inversion", "frontier:generic_2",
                     primary=True, chain="fp_inversion")
    for name, chain in chains.items():
        small, frontier = f"small:{name}", f"frontier:{name}"
        yield difference("small_vs_frontier_same_guides", small, frontier, chain=name)
        baseline = f"generic_{len(chain)}"
        if name == baseline:
            continue
        if name != "fp_inversion":
            yield difference("small_guided_vs_frontier_generic", small, f"frontier:{baseline}", chain=name)
        for role in ROLES:
            yield difference("guide_lift", f"{role}:{name}", f"{role}:{baseline}", role=role, chain=name)
        yield {"comparison": "small_minus_frontier_lift", "chain": name, "terms": {
            small: 1, f"small:{baseline}": -1, frontier: -1, f"frontier:{baseline}": 1,
        }}
    for role in ROLES:
        for name, left, right in (
            ("order", "fp_inversion", "inversion_fp"),
            ("order", "fp_inversion_sensitivity", "fp_sensitivity_inversion"),
            ("add_inversion", "fp_inversion", "fp_generic"),
            ("add_first_principles", "fp_inversion", "generic_inversion"),
            ("third_guide", "fp_inversion_sensitivity", "fp_inversion_generic"),
            ("extra_generic_pass", "fp_generic", "fp"),
            ("extra_generic_pass", "fp_inversion_generic", "fp_inversion"),
            ("extend_chain", "fp_inversion", "fp"),
            ("extend_chain", "fp_inversion_sensitivity", "fp_inversion"),
        ):
            if left in chains and right in chains:
                yield difference(name, f"{role}:{left}", f"{role}:{right}", role=role)


def build_plan(suite, settings, repeats=1, seed=DEFAULT_SEED):
    validate_settings(settings)
    cases, cards, _, _, hashes = study_inputs(argparse.Namespace(
        design=PILOT_DESIGN, case=None, pair=None, repeats=repeats,
    ))
    families = {key: case["base_case"] for key, case in cases.items()}
    if len(set(families.values())) != 10 or len(cases) != 20:
        raise ValueError("The model pilot requires ten paired families.")
    chains = SUITES[suite]
    if any(guide not in cards for chain in chains.values() for guide in chain):
        raise ValueError("Every assigned guide must have a framework card.")
    conditions = [{"id": f"{role}:{name}", "role": role, "chain": chain}
                  for role in ROLES for name, chain in chains.items()]
    example = next(iter(cases.values()))
    slots = {arm["id"]: list(stage_slots(example, arm)[:-1]) for arm in conditions}
    per_model = {key: value for key, value in slots.items() if key.startswith("small:")}
    schedule = list(map(list, blocked_trials(cases, conditions, repeats, Random(seed))))
    plan = {
        "design": "model-pilot", "suite": suite, "seed": seed, "repeats": repeats, "settings": settings,
        "source_sha256": {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in SOURCES},
        "input_sha256": hashes, "case_families": families, "objective_cases": list(cases),
        "context_study": True, "context_slots": slots, "conditions": conditions,
        "contrasts": list(contrasts(chains)), "schedule": schedule,
        "budget": forecast(settings, per_model, len(cases), repeats),
        "first_family_budget": forecast(settings, per_model, 2, 1),
    }
    return plan, cases, cards


def model_audit(plan, results):
    """Require a single reported identity per configuration and distinct identities across roles."""
    models = plan["settings"]["models"]
    audit = {}
    identities = set()
    for role in ROLES:
        attempts = [a for row in results if row["role"] == role
                    for stage in row["stages"].values() for a in stage]
        observed = resolved_models(attempts)
        identities.update(observed["models"])
        requested = models[role]["id"].split(":", 1)[1]
        matches = (len(observed["models"]) == 1 and not observed["unknown"]
                   and re.fullmatch(re.escape(requested) + r"(?:-\d{4}-\d{2}-\d{2})?",
                                    next(iter(observed["models"]))) is not None)
        audit[role] = {**observed, "requested": models[role]["id"], "matches_request": matches,
                       "cost": usage_cost(attempts, models[role]["usd_per_million"])}
    stable = len(identities) == 2 and all(a["matches_request"] for a in audit.values())
    priced = [a["cost"]["reported_usage_usd"] for a in audit.values()]
    return {"roles": audit, "distinct_and_stable": stable,
            "reported_usage_usd": round(sum(n for n in priced if n is not None), 8) if any(priced) else None,
            "unpriced_attempts": sum(a["cost"]["unpriced"] for a in audit.values())}


def report(plan, results, mode):
    summaries, _, estimates = summarize_trials(plan, results)
    primary = next(item for item in estimates if item.get("primary"))
    complete = (len(results) == len(plan["schedule"])
                and all(row["status"] in ("completed", "invalid_output") for row in results))
    audit = model_audit(plan, results) if mode == "run" else None
    if not audit or not audit["distinct_and_stable"] or not complete:
        for estimate in estimates:
            paired = estimate["paired_variant_success"]
            if "family_interval" in paired:
                paired["family_interval"] = None
    for summary, arm in zip(summaries, plan["conditions"], strict=True):
        if audit:
            attempts = [a for row in results if row["condition"] == arm["id"]
                        for stage in row["stages"].values() for a in stage]
            rates = plan["settings"]["models"][arm["role"]]["usd_per_million"]
            cost = usage_cost(attempts, rates)
            wins = summary["passed_variant_groups"]
            cost["usd_per_family_pass"] = (
                round(cost["reported_usage_usd"] / wins, 6)
                if complete and audit["distinct_and_stable"] and wins and not cost["unpriced"] else None
            )
            summary["cost"] = cost
    return {
        "mode": mode, "suite": plan["suite"], "complete": complete, "updated_at": utc_now(),
        "planned_trajectories": len(plan["schedule"]), "statuses": dict(Counter(r["status"] for r in results)),
        "model_audit": audit, "primary": primary["paired_variant_success"],
        "summaries": summaries, "contrasts": estimates,
    }


def execute(plan, cases, cards, clients, directory=None, preflight=False):
    """Checkpoint each trial separately. A transport error pauses the entire schedule."""
    arms = {arm["id"]: arm for arm in plan["conditions"]}
    results = []
    schedule = plan["schedule"]
    if preflight:
        schedule = schedule[:2 * len(arms)]
    for index, (case_id, condition, repeat) in enumerate(schedule):
        path = directory / f"trial-{index:05}.json" if directory else None
        arm = arms[condition]
        role = arm["role"]
        row = {"case": case_id, "condition": condition, "repeat": repeat, "role": role,
               "status": "in_progress", "route_correct": None,
               "stages": {slot: [] for slot in stage_slots(cases[case_id], arm)}}
        if path and path.exists():
            row = json.loads(path.read_text())
            if trial_key(row) != (case_id, condition, repeat) or row["role"] != role:
                raise ValueError(f"Trial assignment differs from the frozen schedule at {path}.")
        results.append(row)
        if row["status"] in ("completed", "invalid_output"):
            continue
        row.pop("error", None)
        row["status"] = "in_progress"
        row.update(run_case(cases[case_id], arm, cards, clients[role], stages=row["stages"],
                            checkpoint=checkpointer(path, row)))
        if path:
            write_artifact(path, row)
        if row["status"] == "request_error":
            break
    return results


def run_study(mode, plan, cases, cards, directory, resume=False, preflight=False):
    if mode == "run" and not directory:
        raise ValueError("Specify a new --output directory for a live run.")
    if resume and (not directory or preflight):
        raise ValueError("Resume the saved run with --output and omit --preflight.")
    if directory:
        directory.mkdir(parents=True, exist_ok=True)
    manifest = directory / "manifest.json" if directory else None
    with locked_artifact(manifest):
        frozen = {"mode": mode, "plan": plan}
        if resume:
            if not manifest.is_file() or json.loads(manifest.read_text()) != frozen:
                raise ValueError("Resume requires the original mode, settings, data, code and schedule.")
        elif directory and any(p.name != "manifest.json.lock" for p in directory.iterdir()):
            raise ValueError("Use an empty output directory or --resume.")
        settings = plan["settings"]
        if mode == "demo":
            clients = dict.fromkeys(ROLES, reference_responder(cases))
        else:
            clients = {role: make_client(settings["models"][role]["id"], settings["max_output_tokens"],
                                         reasoning_effort=settings["reasoning_effort"]) for role in ROLES}
        if directory and not resume:
            write_artifact(manifest, frozen, pretty=True)
        results = execute(plan, cases, cards, clients, directory, preflight)
        result = report(plan, results, mode)
        if directory:
            write_artifact(directory / "report.json", result, pretty=True)
        if results[-1]["status"] == "request_error":
            raise ValueError(f"{results[-1]['error']} Run paused. Inspect the report and use --resume.")
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("cost", "plan", "demo", "run"))
    parser.add_argument("--suite", choices=SUITES, default="core")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--output", type=Path, help="New run directory for the manifest, trials and report")
    parser.add_argument("--preflight", action="store_true", help="Stop after the first family and repeat")
    parser.add_argument("--resume", action="store_true", help="Continue the original frozen schedule")
    args = parser.parse_args()
    try:
        settings = json.loads(args.config.read_text())
        plan, cases, cards = build_plan(args.suite, settings, args.repeats, args.seed)
        if args.mode in ("plan", "cost"):
            if args.output or args.resume or args.preflight:
                parser.error("Use --output, --resume or --preflight with demo or run.")
            keys = ("suite", "repeats", "settings", "budget", "first_family_budget")
            print(json.dumps(plan if args.mode == "plan" else {k: plan[k] for k in keys}, indent=2))
            return
        result = run_study(args.mode, plan, cases, cards, args.output, args.resume, args.preflight)
        print(json.dumps({k: v for k, v in result.items() if k not in ("summaries", "contrasts")}, indent=2))
        if args.mode == "run" and not result["model_audit"]["distinct_and_stable"]:
            parser.error("Model identities were missing, inconsistent or unexpected. Inspect the saved report.")
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

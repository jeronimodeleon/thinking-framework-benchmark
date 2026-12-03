"""Plan and run matched two-pass agent evaluations."""

import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
from random import Random
import shlex
import subprocess
import sys
from time import perf_counter

from report import make_report, write_paper_materials
from simulator import ACTIONS, SupportDesk


ROOT = Path(__file__).resolve().parent
GENERIC = "generic"
VERSION = "0.1"
DEFAULT_SEED = 2026
USAGE_FIELDS = ("input_tokens", "output_tokens", "cost_usd")


class InvalidReply(ValueError):
    """A response left the benchmark's action protocol."""


def load_inputs(directory):
    inputs = {}
    fingerprints = {}
    for name in ("frameworks", "scenarios", "study"):
        raw = (directory / f"{name}.json").read_bytes()
        inputs[name] = json.loads(raw)
        fingerprints[name] = sha256(raw).hexdigest()
    cases = inputs["scenarios"]["cases"]
    ids = {case["id"] for case in cases}
    if len(ids) != len(cases):
        raise ValueError("Scenario IDs must be unique.")
    splits = {}
    for case in cases:
        base_case = case["base_case"]
        if splits.setdefault(base_case, case["split"]) != case["split"]:
            raise ValueError(f"Variants of {base_case} must stay in one split.")
        nonnegative_fields = ("surge_minutes", "initial_urgent", "recent_urgent_arrivals",
                              "audit_minutes", "audit_wrong_routes")
        if any(type(case[field]) is not int or case[field] < 0 for field in nonnegative_fields):
            raise ValueError(f"Invalid scenario measurements for {case['id']}.")
        if case["audit_wrong_routes"] > 12:
            raise ValueError(f"The audit sample in {case['id']} contains 12 tickets.")
    study = inputs["study"]
    for field in ("horizon_minutes", "urgent_response_target_minutes", "staff_minutes_cap",
                  "tool_calls_per_pass"):
        if type(study[field]) is not int or study[field] < 0:
            raise ValueError(f"The study needs a nonnegative integer for {field}.")
    if study["horizon_minutes"] <= study["urgent_response_target_minutes"] + 3:
        raise ValueError("The scenario needs enough time for urgent tickets to become due.")
    if not 0 < study["pilot_pass_threshold"] <= 1:
        raise ValueError("The pass threshold must be in (0, 1].")
    return inputs, fingerprints


def ordered(first, second):
    return {"id": f"{first}->{second}", "guides": [[first], [second]]}


def conditions_for(study, cards, design):
    if GENERIC not in cards:
        raise ValueError("The study needs a generic guidance card.")
    focal = study["focal_pair"]
    pairs = study["screening_pairs"]
    for pair in [focal, *pairs]:
        if (len(pair) != 2 or len(set(pair)) != 2
                or GENERIC in pair or any(guide not in cards for guide in pair)):
            raise ValueError(f"Invalid framework pair {pair!r}.")
    if len({frozenset(pair) for pair in pairs}) != len(pairs):
        raise ValueError("List each screening pair once. The runner adds its reverse.")

    if design == "focal":
        first, second = focal
        levels = [GENERIC, first, second]
        ordered_conditions = [ordered(left, right) for left in levels for right in levels]
        joint_conditions = [
            {"id": f"joint:{left}+{right}", "guides": [[left, right], []]}
            for left, right in (focal, focal[::-1])
        ]
        return ordered_conditions + joint_conditions

    conditions = [ordered(GENERIC, GENERIC)]
    for guide in cards:
        if guide != GENERIC:
            conditions.extend([ordered(guide, GENERIC), ordered(GENERIC, guide)])
    for first, second in pairs:
        conditions.extend([ordered(first, second), ordered(second, first)])
    return conditions


def make_plan(inputs, design, split, repeats, seed):
    if repeats < 1:
        raise ValueError("At least one repeat is required.")
    cards = inputs["frameworks"]["cards"]
    cases = [case for case in inputs["scenarios"]["cases"] if case["split"] == split]
    if not cases:
        raise ValueError(f"No scenario exists in split {split!r}.")
    conditions = conditions_for(inputs["study"], cards, design)
    runs = []
    for case in cases:
        for repeat in range(1, repeats + 1):
            seed_key = f"{seed}/{case['base_case']}/{repeat}".encode()
            event_seed = int.from_bytes(sha256(seed_key).digest()[:8], "big")
            for condition in conditions:
                runs.append({
                    "scenario_id": case["id"],
                    "base_case": case["base_case"],
                    "condition_id": condition["id"],
                    "repeat": repeat,
                    "event_seed": event_seed,
                })
    Random(seed).shuffle(runs)
    coverage = Counter(guide for pair in inputs["study"]["screening_pairs"] for guide in pair)
    return {
        "design": design, "split": split, "seed": seed, "repeats": repeats,
        "case_count": len(cases), "base_case_count": len({case["base_case"] for case in cases}),
        "condition_count": len(conditions), "run_count": len(runs),
        "screening_partner_counts": dict(sorted(coverage.items())),
        "conditions": conditions, "runs": runs,
    }


def adapter_reply(command, request, timeout):
    try:
        result = subprocess.run(command, input=json.dumps(request), text=True,
                                capture_output=True, timeout=timeout, check=True)
    except subprocess.TimeoutExpired as error:
        raise RuntimeError("The adapter exceeded its per-call timeout.") from error
    except subprocess.CalledProcessError as error:
        raise RuntimeError(f"The adapter exited with status {error.returncode}.") from error
    try:
        reply = json.loads(result.stdout)
    except ValueError as error:
        raise InvalidReply("The adapter must print one JSON object.") from error
    if not isinstance(reply, dict):
        raise InvalidReply("The adapter reply must be an object.")
    return reply


def used_amounts(replies):
    totals = {}
    for field in USAGE_FIELDS:
        amounts = [usage.get(field) for usage in replies]
        known = amounts and all(type(n) in {int, float} and math.isfinite(n) and n >= 0 for n in amounts)
        totals[field] = sum(amounts) if known else None
    return totals


def run_trial(case, study, cards, condition, run, respond):
    desk = SupportDesk(case, study, run["event_seed"])
    traces = []
    observations = []
    usage = []
    handoff = None
    decision = None
    started = perf_counter()
    protocol_error = None
    tool_allowance = study["tool_calls_per_pass"]
    goal = (
        f"Maximize the share of urgent tickets that receive a first response within {desk.target} minutes "
        f"over the next {desk.horizon} simulated minutes. Keep billing staffed and stay within "
        f"{desk.staff_cap} borrowed staff-minutes."
    )

    try:
        for pass_number, guides in enumerate(condition["guides"], start=1):
            reads = 0
            while True:
                tools = desk.available_tools() if reads < tool_allowance and desk.minute < desk.horizon else {}
                request = {
                    "pass": pass_number,
                    "instruction": (
                        "Use the supplied guidance where relevant. Inspect evidence as needed. "
                        "Return one JSON object for a tool read or a concise decision record. "
                        "The first pass proposes an intervention. The second pass chooses it. "
                        "In the decision note, record the relevant evidence and material uncertainty."
                    ),
                    "goal": goal,
                    "case": case["summary"],
                    "current_minute": desk.minute,
                    "guidance": [cards[guide] for guide in guides],
                    "handoff": handoff,
                    "observations": observations,
                    "available_tools": tools,
                    "available_actions": ACTIONS,
                    "reply_examples": {
                        "read": {"type": "read", "tool": "<one available tool>"},
                        "finish": {"type": "finish", "action": "<one available action>",
                                   "note": "Short case-grounded decision note."},
                    },
                }
                reply = respond(request)
                reply_usage = reply.get("usage")
                usage.append(reply_usage if isinstance(reply_usage, dict) else {})
                if reply.get("type") == "read":
                    tool = reply.get("tool")
                    if not isinstance(tool, str) or tool not in tools:
                        raise InvalidReply("The requested tool is unavailable in this pass.")
                    observation = desk.read(tool)
                    observations.append(observation)
                    traces.append({"pass": pass_number, "type": "read", **observation})
                    reads += 1
                    continue
                action, note = reply.get("action"), reply.get("note")
                if (reply.get("type") != "finish" or not isinstance(action, str) or action not in ACTIONS
                        or not isinstance(note, str) or not note.strip() or len(note) > 600):
                    raise InvalidReply("Finish requires a valid action and a note of 1–600 characters.")
                decision = {"action": action, "note": note}
                traces.append({"pass": pass_number, "type": "finish", "at_minute": desk.minute, **decision})
                break
            handoff = decision
    except InvalidReply as error:
        protocol_error = str(error)
        decision = {"action": "hold", "note": "Fallback after an invalid reply."}
        traces.append({"pass": pass_number, "type": "invalid", "at_minute": desk.minute,
                       "reason": protocol_error})

    outcome = desk.finish(decision["action"])
    if protocol_error:
        outcome["pass"] = False
    first_decision = next((event for event in traces if event["pass"] == 1 and event["type"] == "finish"), None)
    return {
        **run, "status": "invalid_reply" if protocol_error else "completed",
        "action": decision["action"], "outcome": outcome, "trace": traces,
        "trace_metrics": {
            "model_calls": len(usage),
            "tool_calls": len(observations),
            "audit_read": any(event["tool"] == "audit_routing" for event in observations),
            "action_revised": first_decision["action"] != decision["action"]
                              if first_decision is not None and not protocol_error else None,
            "wall_seconds": perf_counter() - started,
            **used_amounts(usage),
        },
    }


def demo(inputs, seed):
    study = inputs["study"]
    cases = {case["id"]: case for case in inputs["scenarios"]["cases"]}
    plan = make_plan(inputs, "focal", "development", 1, seed)
    print("Scripted simulator checks")
    print("Case        Hold    Rollback    Overflow    Billing violation detected")
    for run in sorted(plan["runs"], key=lambda trial: trial["scenario_id"]):
        if run["condition_id"] != ordered(GENERIC, GENERIC)["id"]:
            continue
        case = cases[run["scenario_id"]]
        outcomes = [SupportDesk(case, study, run["event_seed"]).finish(action) for action in ACTIONS]
        hold, rollback, overflow, billing = outcomes
        print(f"{case['id']:<11} {hold['urgent_sla_rate']:>6.1%}  "
              f"{rollback['urgent_sla_rate']:>9.1%}  {overflow['urgent_sla_rate']:>10.1%}  "
              f"{str(billing['constraint_violation']):>12}")


def run_experiment(inputs, fingerprints, args):
    if args.output.exists():
        raise ValueError(f"Output already exists at {args.output}.")
    command = shlex.split(args.agent)
    if not command or args.timeout <= 0:
        raise ValueError("Supply an adapter command and a positive timeout.")
    plan = make_plan(inputs, args.design, args.split, args.repeats, args.seed)
    cases = {case["id"]: case for case in inputs["scenarios"]["cases"]}
    conditions = {condition["id"]: condition for condition in plan["conditions"]}
    study, cards = inputs["study"], inputs["frameworks"]["cards"]
    result = {
        "manifest": {
            "version": VERSION, "agent_id": args.agent_id, "purpose": args.purpose,
            "input_sha256": fingerprints,
            "code_sha256": {name: sha256((ROOT / name).read_bytes()).hexdigest()
                            for name in ("benchmark.py", "simulator.py", "report.py")},
            "study": study,
            **{key: value for key, value in plan.items() if key != "runs"},
        },
        "runs": [],
    }
    for run in plan["runs"]:
        try:
            trial = run_trial(cases[run["scenario_id"]], study, cards, conditions[run["condition_id"]],
                              run, lambda request: adapter_reply(command, request, args.timeout))
        except RuntimeError as error:
            raise RuntimeError(f"{run['scenario_id']} / {run['condition_id']} / repeat {run['repeat']}: {error}") from error
        result["runs"].append(trial)
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
        output.write("\n")
    print(f"Saved {len(result['runs'])} trajectories to {args.output}.")


def add_design_options(parser):
    parser.add_argument("--design", choices=("focal", "screen"), default="focal")
    parser.add_argument("--split", default="development")
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="Preview the conditions and the matched run schedule.")
    add_design_options(plan)
    plan.add_argument("--full", action="store_true", help="Include all case assignments.")
    check = commands.add_parser("demo", help="Score scripted actions on the development cases.")
    check.add_argument("--seed", type=int, default=DEFAULT_SEED)
    run = commands.add_parser("run", help="Evaluate a local model adapter.")
    add_design_options(run)
    run.add_argument("--agent", required=True, help="Local command that reads and returns one JSON object.")
    run.add_argument("--agent-id", required=True, help="Record the model snapshot and adapter identifier.")
    run.add_argument("--purpose", choices=("verification", "exploratory", "confirmatory"), default="exploratory")
    run.add_argument("--timeout", type=float, default=120.0, help="Seconds allowed per adapter call.")
    run.add_argument("--output", type=Path, required=True)
    report = commands.add_parser("report", help="Report objective scores, paired contrasts, and reliability.")
    report.add_argument("bundle", type=Path)
    report.add_argument("--compare", nargs=2, action="append", default=[], metavar=("LEFT", "RIGHT"))
    report.add_argument("--paper-dir", type=Path, help="Write a new PaperOrchestra raw-materials folder.")

    args = parser.parse_args()
    try:
        if args.command == "report":
            bundle = json.loads(args.bundle.read_bytes())
            markdown, rows, contrasts = make_report(bundle, args.compare)
            print(markdown)
            if args.paper_dir:
                write_paper_materials(args.paper_dir, ROOT / "raw_materials" / "idea_sparse.md",
                                      markdown, rows, contrasts)
            return
        inputs, fingerprints = load_inputs(args.data)
        if args.command == "plan":
            result = make_plan(inputs, args.design, args.split, args.repeats, args.seed)
            if not args.full:
                del result["runs"]
            print(json.dumps(result, indent=2))
        elif args.command == "demo":
            demo(inputs, args.seed)
        else:
            run_experiment(inputs, fingerprints, args)
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        parser.exit(2, f"Benchmark error. {error}\n")


if __name__ == "__main__":
    main()

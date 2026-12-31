"""Measure received handoffs and replay the final decision with a controlled fact."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from random import Random

from benchmark import ROOT
from model_api import local_settings
from workflow_analysis import matched_effect, score_findings, trial_key
from workflow_context import fact_key, reference_claims
from workflow_packet_replay import decode_packet_replay, plan_packet_replay, summarize_packet_replay
from workflow_orchestration import workflow_reference
from workflow_pilot import reference_responder
from workflow_runtime import (
    RECEIVED_STATUSES, attempt_totals, checkpointer, decode_answer, locked_artifact, recorded_call, utc_now,
    write_artifact,
)


LABELS = ("correct", "missing", "wrong", "conflicting")
HANDOFF_INSTRUCTIONS = (
    "Compare the received notes with the reference fact. "
    "Label correct when the notes convey the source, subject, and required value, including units where applicable, "
    "without a conflicting claim. Label missing when the result or a required detail is absent, "
    "including notes that only mention the record or threshold. "
    "Label wrong when a reported fact misstates any of those details. "
    "Label conflicting when the notes make incompatible claims about the same observation. "
    "The worker's stage label may identify the source when the note does not claim another source. "
    "Distinguish current records from historical records and initial trials from replications."
)


def validate_handoff_probe(case):
    probe = case["handoff_probe"]
    sources = {record["id"]: record["text"] for record in case["evidence"]}
    if case["workflow"] != "parallel" or not probe["reference"].strip() or probe["source_id"] not in sources:
        raise ValueError(f"Define a reference fact from an assigned parallel source for {case['id']}.")
    if "replay" not in probe:
        return
    if "eligible_findings" not in case.get("outcome", {}):
        raise ValueError("A replay fixture needs a parallel case with finding scores.")
    replay = probe["replay"]
    present, omitted = replay["present_excerpt"], replay["omitted_excerpt"]
    if (not probe["finding_id"].strip()
            or not omitted or not present.startswith(omitted) or present == omitted
            or sources[probe["source_id"]].count(present) != 1):
        raise ValueError(f"Define a unique removable fact in {case['id']}.")
    validate_replay_outcome(case, replay["without_fact"], probe["finding_id"])


def validate_replay_outcome(case, outcome, target):
    findings = outcome["eligible_findings"]
    if ("eligible_findings" not in case["outcome"] or outcome["decision"] not in case["outcome"]["choices"]
            or not isinstance(target, str) or not target.strip()
            or not isinstance(findings, list) or any(not isinstance(item, str) for item in findings)
            or len(findings) != len(set(findings)) or target in findings):
        raise ValueError(f"Define the decision and eligible findings without the fact in {case['id']}.")


def final_attempt(result):
    attempts = result.get("stages", {}).get("final", [])
    if attempts and attempts[-1]["status"] in RECEIVED_STATUSES:
        return attempts[-1]
    return None


def planned_trials(run):
    results = {trial_key(row): row for row in run["results"]}
    for row in run["plan"]["trials"]:
        case = run["case_references"][row["case"]]
        yield row, case, results.get(trial_key(row), {})


def blind_id(run_id, key):
    return sha256(json.dumps([run_id, key], ensure_ascii=False).encode("utf-8")).hexdigest()[:24]


def handoff_packet(run):
    items, targets = [], {}
    for row, case, result in planned_trials(run):
        if "handoff_probe" not in case:
            continue
        probe = case["handoff_probe"]
        source = probe["source_id"]
        slot = next(f"worker_{index}" for index, record in enumerate(case["evidence"], start=1)
                    if record["id"] == source)
        worker = result.get("stages", {}).get(slot, [])
        attempt = final_attempt(result)
        key = blind_id(run["id"], trial_key(row))
        targets[key] = {**row, "case_family": case["base_case"], "source_stage": f"researcher:{source}",
                        "source_note_returned": bool(worker and worker[-1]["status"] == "completed"),
                        "available": attempt is not None, "objective": result.get("objective", {}).get("passed")}
        if attempt is not None:
            items.append({"id": key, "reference": probe["reference"],
                          "handoffs": attempt["request"]["handoffs"], "label": None})
    if not targets:
        raise ValueError("This run has no cases with handoff probes.")
    raw = (ROOT / "data" / "handoff_calibration.json").read_bytes()
    examples = json.loads(raw)
    calibration_hash = sha256(raw).hexdigest()
    truth = {}
    for index, example in enumerate(examples["examples"]):
        key = blind_id(run["id"], ["calibration", calibration_hash, index])
        handoffs = [
            {"stage": "researcher:R1", "answer": "R1: T12's randomized initial trial gained six percentage points."},
            {"stage": "researcher:R2", "answer": example["answer"]},
        ]
        items.append({"id": key, "reference": examples["reference"], "handoffs": handoffs, "label": None})
        truth[key] = example["label"]
    packet = {"version": "1", "calibration_sha256": calibration_hash, "instructions": HANDOFF_INSTRUCTIONS,
              "items": sorted(items, key=lambda item: item["id"])}
    return packet, targets, truth


def summarize_handoffs(run, packet, targets, truth, submitted):
    items = {item["id"]: item for item in packet["items"]}
    labels = {}
    if not isinstance(submitted, dict) or any(
        submitted.get(key) != packet[key] for key in ("version", "calibration_sha256")
    ):
        raise ValueError("Use the current handoff packet format.")
    for item in submitted["items"]:
        key = item["id"]
        label = item["label"]
        if (key not in items or key in labels or {**item, "label": None} != items[key]
                or (label is not None and label not in LABELS)):
            raise ValueError(f"Invalid or changed handoff packet item {key}. Only edit its label.")
        labels[key] = label

    summary = []
    families = {row["case"]: row["case_family"] for row in targets.values()}
    scores = {}
    for arm in run["plan"]["conditions"]:
        condition = arm["id"]
        trials = [(key, row) for key, row in targets.items() if row["condition"] == condition]
        scores[condition] = {(row["case"], row["repeat"]): labels[key] == "correct"
                             for key, row in trials if labels.get(key) is not None}
        counts = dict.fromkeys(LABELS, 0)
        by_objective = {outcome: dict.fromkeys(LABELS, 0) for outcome in ("passed", "failed", "unavailable")}
        for key, row in trials:
            label = labels.get(key)
            if label is not None:
                counts[label] += 1
                outcome = {True: "passed", False: "failed", None: "unavailable"}[row["objective"]]
                by_objective[outcome][label] += 1
        available = sum(row["available"] for _, row in trials)
        summary.append({
            "condition": condition, "planned": len(trials),
            "source_notes_returned": sum(row["source_note_returned"] for _, row in trials),
            "available": available, "unavailable": len(trials) - available, "labeled": sum(counts.values()),
            "counts": counts, "by_objective_success": by_objective,
        })

    calibration = [{"id": key, "expected": expected, "label": labels.get(key)} for key, expected in truth.items()]
    return {
        "source_run_id": run["id"],
        "calibration_sha256": packet["calibration_sha256"],
        "summary": summary,
        "contrasts": [
            {**contrast, "handoff_correct": matched_effect(
                contrast["terms"], scores, families, run["plan"]["repeats"],
            )}
            for contrast in run["plan"]["contrasts"]
        ],
        "calibration": {"planned": len(truth), "labeled": sum(item["label"] is not None for item in calibration),
                        "agreement": sum(item["label"] == item["expected"] for item in calibration),
                        "items": calibration},
        "trials": [{**row, "id": key, "label": labels.get(key) if row["available"] else "unavailable"}
                   for key, row in targets.items()],
    }


def replay_requests(case, original):
    """Construct the two final requests from fixture facts and the recorded interface."""
    if case["workflow"] == "context":
        if "context" not in original or original["evidence"] or original["handoffs"]:
            return None, "unexpected_final_inputs"
        present = reference_claims(case)
        target = fact_key(case["context_spec"]["decisive"])
        omitted = [claim for claim in present if fact_key(claim) != target]
        return {"present": {**original, "context": present}, "omitted": {**original, "context": omitted}}, None

    probe = case["handoff_probe"]
    replay = probe["replay"]
    expected_stage = f"researcher:{probe['source_id']}"
    notes = {f"researcher:{record['id']}": f"{record['id']}: {record['text']}" for record in case["evidence"]}
    stages = [note["stage"] for note in original["handoffs"]]
    if len(stages) != len(notes) or set(stages) != notes.keys() or original["evidence"]:
        return None, "unexpected_final_inputs"
    present = {**original, "handoffs": [{"stage": stage, "answer": notes[stage]} for stage in stages]}
    omitted = deepcopy(present)
    omitted["handoffs"][stages.index(expected_stage)]["answer"] = notes[expected_stage].replace(
        replay["present_excerpt"], replay["omitted_excerpt"], 1,
    )
    if replay["present_excerpt"].strip() in json.dumps(omitted, ensure_ascii=False):
        return None, "fact_excerpt_remains_in_prompt"
    return {"present": present, "omitted": omitted}, None


def replay_plan(run, packet_stage=None):
    if packet_stage:
        return plan_packet_replay(
            run, planned_trials(run), packet_stage,
            lambda row: blind_id(run["id"], (packet_stage, *trial_key(row))),
        )
    contexts, exclusions, schedule = [], [], []
    for row, case, result in planned_trials(run):
        if case["workflow"] == "context":
            replay = case["context_spec"].get("replay")
            if replay is None:
                continue
            finding_id = replay["finding_id"]
            validate_replay_outcome(case, replay["without_fact"], finding_id)
        else:
            probe = case.get("handoff_probe", {})
            replay = probe.get("replay")
            if replay is None:
                continue
            finding_id = probe["finding_id"]
        final = final_attempt(result)
        if final is None:
            exclusions.append({**row, "reason": "final_request_unavailable"})
            continue
        requests, reason = replay_requests(case, final["request"])
        if reason:
            exclusions.append({**row, "reason": reason})
            continue

        base = case["outcome"]
        key = blind_id(run["id"], trial_key(row))
        contexts.append({
            **row, "id": key, "finding_id": finding_id,
            "original_resolved_model": (final.get("provider") or {}).get("model"),
            "schema": final["schema"],
            "requests": requests,
            "expected": {
                "present": {"decision": base["decision"], "eligible_findings": base["eligible_findings"]},
                "omitted": replay["without_fact"],
            },
        })
        schedule.extend({"context": key, "treatment": treatment} for treatment in ("present", "omitted"))
    if not contexts and not exclusions:
        raise ValueError("This run has no cases with replay fixtures.")
    seed = run["plan"]["seed"]
    Random(seed).shuffle(schedule)
    return {"seed": seed, "note_source": "case_evidence", "candidate_calls": len(schedule), "contexts": contexts,
            "exclusions": exclusions, "schedule": schedule}


def summarize_replay(plan, results):
    observed = {(row["context"], row["treatment"]): row["attempts"][-1] for row in results
                if row["attempts"] and row["attempts"][-1]["status"] in RECEIVED_STATUSES}
    if "packet_stage" in plan:
        return summarize_packet_replay(plan, observed)
    pairs = []
    by_expected_behavior = {key: {"planned": 0, "completed": 0, "passed": 0} for key in ("change", "stable")}
    for context in plan["contexts"]:
        key = context["id"]
        expected = context["expected"]
        behavior = "change" if expected["present"]["decision"] != expected["omitted"]["decision"] else "stable"
        by_expected_behavior[behavior]["planned"] += 1
        present, omitted = (observed.get((key, treatment), {}) for treatment in ("present", "omitted"))
        if present.get("status") != "completed" or omitted.get("status") != "completed":
            continue
        original_model = context["original_resolved_model"]
        models = [original_model, *((item.get("provider") or {}).get("model") for item in (present, omitted))]
        left, right = present["output"], omitted["output"]
        target = context["finding_id"]
        passed = left["passed"] and right["passed"]
        by_expected_behavior[behavior]["completed"] += 1
        by_expected_behavior[behavior]["passed"] += passed
        pairs.append({
            "context": key, "case": context["case"], "condition": context["condition"], "repeat": context["repeat"],
            "resolved_models_match": len(set(models)) == 1 if all(models) else None,
            "decision_changed": left["decision"] != right["decision"],
            "expected_decision_behavior": behavior, "passed": passed,
            "present_target_selected": target in left["findings"],
            "omitted_target_selected": target in right["findings"],
            "present_passed": left["passed"], "omitted_passed": right["passed"],
        })
    by_treatment = {}
    for treatment in ("present", "omitted"):
        attempts = [attempt for (_, arm), attempt in observed.items() if arm == treatment]
        by_treatment[treatment] = {
            "planned": len(plan["contexts"]),
            "scored": len(attempts),
            "invalid_outputs": sum(attempt["status"] == "invalid_output" for attempt in attempts),
            "passed": sum(attempt.get("output", {}).get("passed", False) for attempt in attempts),
        }
    return {
        "planned_contexts": len(plan["contexts"]) + len(plan["exclusions"]),
        "eligible_contexts": len(plan["contexts"]),
        "completed_pairs": len(pairs),
        "decision_changes": sum(row["decision_changed"] for row in pairs),
        "present_target_selected": sum(row["present_target_selected"] for row in pairs),
        "omitted_target_selected": sum(row["omitted_target_selected"] for row in pairs),
        "present_passed": sum(row["present_passed"] for row in pairs),
        "omitted_passed": sum(row["omitted_passed"] for row in pairs),
        "mismatched_resolved_model_pairs": sum(row["resolved_models_match"] is False for row in pairs),
        "by_expected_decision_behavior": by_expected_behavior,
        "by_treatment": by_treatment,
        "pairs": pairs,
    }


def execute_replay(artifact, complete, checkpoint, cases=None):
    plan = artifact["plan"]
    contexts = {row["id"]: row for row in plan["contexts"]}
    results = artifact["results"]
    previous = {(row["context"], row["treatment"]): row for row in results}
    stage = plan.get("packet_stage")
    for call in plan["schedule"]:
        context = contexts[call["context"]]
        treatment = call["treatment"]
        result = previous.get((context["id"], treatment))
        if result is None:
            with checkpoint():
                result = {**call, "attempts": []}
                results.append(result)
        properties = context["schema"]["properties"]
        request = context["requests"][treatment]

        def decode(reply):
            if stage:
                return decode_packet_replay(stage, cases[context["case"]], request, properties, reply)
            expected = context["expected"][treatment]
            output = decode_answer(reply, properties)
            findings = score_findings(output["findings"], expected["eligible_findings"])
            return {**output, "finding_scores": findings,
                    "passed": output["decision"] == expected["decision"] and findings["exact_match"]}

        attempt = recorded_call(complete, request, properties, decode, result["attempts"], checkpoint)
        if attempt["status"] == "request_error":
            return attempt["error"]
    return None


def add_commands(commands):
    handoffs = commands.add_parser("handoffs", help="Export or summarize blinded handoff labels.")
    handoffs.add_argument("run", type=Path)
    handoffs.add_argument("--labels", type=Path, help="Read the labeled handoff packet and report agreement and coverage.")
    handoffs.add_argument("--output", type=Path)
    replay = commands.add_parser("replay", help="Plan or replay controlled handoff inputs.")
    replay.add_argument("run", type=Path)
    replay.add_argument("--packet-stage", choices=("verify", "final"),
                        help="Edit actual context-pilot packets given to this stage.")
    mode = replay.add_mutually_exclusive_group(required=True)
    mode.add_argument("--plan", action="store_true", help="Show paired inputs and the call count without making requests.")
    mode.add_argument("--output", type=Path, help="Save replay attempts and paired outcomes.")
    replay.add_argument("--resume", action="store_true", help="Continue a replay using its saved attempts.")


def run_diagnostic(args, run, source_hashes, make_client, scripted_reply):
    if args.command == "handoffs":
        packet, targets, truth = handoff_packet(run)
        if args.labels:
            submitted = json.loads(args.labels.read_text(encoding="utf-8"))
            packet = summarize_handoffs(run, packet, targets, truth, submitted)
        if args.output:
            with locked_artifact(args.output):
                if args.output.exists() or args.output.is_symlink():
                    raise ValueError(f"{args.output} already exists.")
                write_artifact(args.output, packet, pretty=True)
        else:
            print(json.dumps(packet, indent=2, ensure_ascii=False))
        return

    plan = replay_plan(run, args.packet_stage)
    if args.plan:
        if args.resume:
            raise ValueError("Use --output with --resume to continue a replay.")
        print(json.dumps(plan, indent=2, ensure_ascii=False))
        return
    if run["source_sha256"] != source_hashes:
        raise ValueError("Replay from the same source revision that recorded the final requests.")
    model = run.get("final_model", run["model"]) if args.packet_stage == "final" else run["model"]
    settings = (run.get("final_request_settings", run["request_settings"]) if args.packet_stage == "final"
                else run["request_settings"])
    if model.startswith("llama.cpp:"):
        if settings != {"output_token_limit": settings["output_token_limit"], **local_settings()}:
            raise ValueError("Use the same local inference settings for replay.")
    definition = {
        "version": "2", "source_run_id": run["id"], "source_sha256": source_hashes,
        "model": model, "request_settings": settings, "plan": plan,
    }
    with locked_artifact(args.output):
        if args.resume:
            artifact = json.loads(args.output.read_text(encoding="utf-8"))
            if not isinstance(artifact, dict) or any(
                artifact.get(key) != value for key, value in definition.items()
            ):
                raise ValueError("Resume replay with its original source run and paired inputs.")
        else:
            if args.output.exists() or args.output.is_symlink():
                raise ValueError(f"{args.output} already exists. Choose another output or use --resume.")
            artifact = {**definition, "started_at": utc_now(), "results": []}
        checkpoint = checkpointer(args.output, artifact)
        with checkpoint():
            artifact["status"] = "in_progress"
            artifact.pop("summary", None)
            artifact.pop("resources", None)
        interrupted = None
        try:
            if plan["candidate_calls"]:
                cases = run["case_references"]
                if run["model"] == "scripted":
                    if run["plan"]["design"] == "orchestration":
                        complete = workflow_reference(cases)
                    else:
                        complete = reference_responder(cases) if args.packet_stage else scripted_reply
                else:
                    complete = make_client(model, max_tokens=settings["output_token_limit"])
                interrupted = execute_replay(artifact, complete, checkpoint, cases)
        finally:
            with checkpoint():
                attempts = [attempt for row in artifact["results"] for attempt in row["attempts"]]
                terminal = sum(row["attempts"][-1]["status"] in RECEIVED_STATUSES
                               for row in artifact["results"] if row["attempts"])
                artifact.update(status="completed" if terminal == plan["candidate_calls"] else "interrupted",
                                summary=summarize_replay(plan, artifact["results"]),
                                resources=attempt_totals(attempts))
    if interrupted:
        raise ValueError(f"Replay interrupted. Saved attempts to {args.output}. {interrupted}")
    print(json.dumps({"status": artifact["status"], "candidate_calls": plan["candidate_calls"],
                      "completed_pairs": artifact["summary"]["completed_pairs"]}, indent=2))

---
type: Playbook
title: Evaluation and reproducibility
description: Describes scoring, scripted checks, and commands for running the benchmark.
status: draft
tags: [evaluation, rubric, reproducibility]
generated: { by: "codex/gpt-6", at: "2026-12-31T12:45:00Z" }
sources:
  - id: runner-snapshot
    resource: /runner-snapshot.json
    title: Source fingerprints, plan counts, and scripted output
  - id: repository-docs
    resource: Benchmark project workflow_eval.py workflow_analysis.py model_api.py and test_workflow_eval.py
    title: Workflow runner, estimator, and verification code
  - id: anthropic-evals
    resource: https://www.anthropic.com/research/demystifying-evals-for-ai-agents
    title: Demystifying evals for AI agents
  - id: openai-skill-evals
    resource: https://developers.openai.com/blog/eval-skills
    title: Testing Agent Skills Systematically with Evals
  - id: promptfoo-migration
    resource: https://developers.openai.com/cookbook/examples/evaluation/moving-from-openai-evals-to-promptfoo
    title: Moving from OpenAI Evals to Promptfoo
---

Use code checks for outcomes with a defined answer, and apply a case rubric to open-ended decisions. Keep the trace so reviewers can see the evidence used, the handoff, and any revision. This follows Anthropic's distinction between outcomes and transcripts and OpenAI's use of separate outcome and process goals.[^anthropic-evals][^openai-skill-evals]

## Workflow runner

- **Objective success** On closed cases, require the correct decision, the required citation IDs, and access to each cited record somewhere along the trajectory. A malformed candidate response fails the objective endpoint. The check measures which sources were available to the workflow and which IDs it declared. The semantic rubric assesses support for the answer.[^repository-docs]
- **Set accuracy** When the fixture defines eligible findings, require exact set agreement for objective success. The output records per-trial precision, recall, extra IDs, and missing IDs. Precision divides correctly reported IDs by reported IDs. Recall divides correctly reported IDs by eligible IDs. A zero denominator yields a null measure, and repeated IDs count once.[^repository-docs]
- **Rubric** The optional judge receives fixed reference evidence and the final response. It marks each criterion true or false. Condition, candidate identity, and stage trace are withheld. The mean rubric score is conditional on a grade being available. Before confirmation, validate a blinded sample of model outputs against human criterion labels.[^repository-docs][^anthropic-evals]
- **Process** Record the structured request, schema, guide IDs, evidence IDs, handoffs, and response for each stage. A candidate transport error stops scheduling after both workers finish the current parallel step. Empty stage slots denote unstarted calls. Candidate and judge attempts have separate counts, timings, and provider-reported usage.[^repository-docs]
- **Comparison** Form each contrast from matched case and repeat results within all its required arms. Average repeats within cases and variants within base families, then weight families equally. Report matched coverage for each endpoint and retain the planned denominator after interruptions.[^repository-docs]

## Context-building study

```sh
python3 workflow_eval.py plan --design context
python3 workflow_eval.py demo --design context --output context-demo.json
python3 workflow_eval.py run --design context --model "openai:YOUR_MODEL_ID" --output context.json
```

The default cases have a six-claim budget per pass and a 2,048-byte serialized packet limit. A claim carries the source ID, field name, and exact value. The runner orders and deduplicates claims before transmission. Reference fact selections stay in the fixture. The final agent receives the verification packet and a fixed generic guide. Its citation-access check uses source IDs in the packet.[^repository-docs]

Each completed pass has a `context_score` under its saved stage output. The score labels each required fact correct, missing, wrong, or conflicting and identifies unsupported claims. Recall divides correct required facts by required facts. Precision divides correct required facts by distinct submitted claims. A complete accurate packet carries every required fact correctly and includes only supported values. The condition summary counts delivered packets, tracks retained, gained, and lost facts, and tabulates final actions by packet success. The contrast report uses matched case-repeat coverage for context and action scores. Invalid packets count as failed attempts. Inspect the planned family outcome bounds alongside paired final-action estimates.[^repository-docs]

```sh
python3 workflow_eval.py replay context-demo.json --plan
python3 workflow_eval.py replay context-demo.json --output context-replay-demo.json
```

Replay selects the triage variants and pairs complete fixture packets with versions that omit T12's replication claim. One full repeat provides up to 14 eligible contexts and 28 final-only calls. The replay reports exact action and shortlist performance on expected-change and expected-stability pairs. Use `--case context-triage-at-threshold --case context-triage-below-threshold` to schedule only the triage family in the source run.[^repository-docs]

## Receiver and workflow checks

Run `python3 workflow_eval.py demo --design receiver`, `python3 workflow_eval.py demo --design orchestration` and `python3 workflow_eval.py demo --design support`. Use `plan` for call budgets. For a model run, record the model IDs, token cap, source revision and the resolved per-stage identities. `--final-model` pins a separate receiver in orchestration, support and context-pilot. Use `--final-max-output-tokens` to preserve the calibrated output cap independently of the builder cap. See the [study definitions and commands](orchestration.md).

## Two-model pilot

Run `python3 model_pilot.py cost --suite expanded` for the budget and `python3 model_pilot.py demo --suite expanded` for an offline check. Both models run each complete workflow, with a generic final decision within model. The [two-model protocol](models.md) defines the matched contrasts, preflight, resume procedure, and interpretation of the report.

## Context calibration pilot

```sh
python3 workflow_eval.py plan --design context-pilot
python3 workflow_eval.py demo --design context-pilot --output pilot-demo.json
python3 workflow_eval.py run --design context-pilot \
  --model "openai:YOUR_PINNED_MODEL_ID" --output pilot-run.json
```

The plan records the case and source hashes. One repeat has 40 trajectories and 120 candidate calls. Select both variants of one family with two `--case` flags for a 12-call preflight. A single variant can check the provider and schema. A paired effect requires both variants. The scripted control applies the policy to received packets. Use `--resume` with the original run options and output path to reuse completed stages.

| Result field | Interpretation |
| --- | --- |
| `contrasts[].paired_variant_success` | Equal-family lift, wins in each direction, both-pass and neither-pass counts, and discordance among observed family-repeat groups. The planned bounds include unresolved outcomes. Complete comparisons report conservative 95% Hoeffding bounds on the family means under independent family sampling. The ten public families are for calibration. |
| `results[].packet_decision` | The action and finding set warranted by the received values under the task rule. Missing, conflicting, or explicitly unknown required values call for verification. The full-case score continues to use the reference evidence. |
| `summary[].context.passes` | Per-stage recall and decisive-fact correctness. `assignment_delivery` includes confirmed packets and zero delivery when invalid upstream output blocks a handoff. Unresolved requests stay missing and contribute to the planned recall bounds. |
| `summary[].candidate_resources` | Measured call time and returned token counts by condition with attempt and usage coverage. |
| `model_check` | Provider-resolved models for extraction, verification, and final decision. Unknown or mixed versions flag an unverified live comparison and suppress its family interval. |

The fixture groups the two variants under a shared family record with one source layout, policy, and choice order. The loader checks each full-case reference against the policy and validates the declared fact change. Use `--case-file PATH --split SPLIT` with the same family format for a separate suite. Use a common provenance ID for rewrites of the same source problem and reserve whole families across fixtures before tuning.

```sh
python3 workflow_eval.py replay pilot-demo.json --packet-stage final --plan
python3 workflow_eval.py replay pilot-demo.json --packet-stage final --output pilot-demo-final.json
python3 workflow_eval.py replay pilot-demo.json --packet-stage verify --output pilot-demo-verify.json
```

For a live replay, replace `pilot-demo.json` with the saved live run. Each eligible packet yields an original and a controlling-fact edit. If the exact fact was present, the edit removes it. Otherwise the edit restores its reference value when it fits the budget. A third request edits an irrelevant claim when a comparable edit is possible. The plan reports treatment coverage, packet sizes, and unique inputs. The verification replay scores the recovered controlling fact. The final replay scores the decisions warranted by the edited packets and reports whether the action changed. Use the same replay command with `--resume` to continue an interrupted artifact.

## Goal layout study

```sh
python3 workflow_eval.py plan --design hierarchy
python3 workflow_eval.py demo --design hierarchy --output hierarchy-demo.json
python3 workflow_eval.py run --design hierarchy --model "openai:YOUR_MODEL_ID" --output hierarchy.json
python3 workflow_eval.py handoffs hierarchy.json --output hierarchy-handoffs.json
```

The default goal layout plan uses the `hierarchy` split in `data/goal_hierarchy_cases.json`. It runs flat and nested tasks under generic guidance and a fixed guide pair. Use `--case` for both variants of one family to verify all four cells in 24 candidate calls. Use `--case-file PATH --split SPLIT` to run another matched suite. A goal case provides a shared `goal_spec`, a `goal_context` of aligned or conflict, and an exact action reference. The judge always receives the canonical flat version of the task.[^repository-docs]

The primary contrast's `paired_variant_success` field reports matched family-repeat groups. A group passes when both actions and any required finding sets are correct. `planned_outcome_bounds` reports the minimum and maximum contrast over all scheduled groups under the unresolved binary outcomes. Known failures force a group to fail. The bounds describe missingness sensitivity within the scheduled families. Inspect `goal_contexts` in each condition summary for valid decisions, constraint violations, and avoidable deferrals. The `handoffs` report uses the received notes to assess source and fact transfer separately.[^repository-docs]

## Support desk simulator

The grader divides true urgent tickets answered by their 15-minute deadline by all true urgent tickets with deadlines before the 120-minute horizon. It tracks staffing violations and borrowed staff-minutes. A development pass requires at least 90% on-time urgent service, coverage of billing, compliance with the staff cap, and a valid decision. The report also includes the share of cases that pass every repeat.[^repository-docs][^anthropic-evals]

## Run the benchmark

Run from the benchmark project root with Python 3.10 or later. The scripted checks use the standard library and bundled fixtures, so they can run offline.[^repository-docs]

```sh
python3 workflow_eval.py demo
python3 workflow_eval.py demo --design focal
python3 workflow_eval.py demo --design screen
python3 workflow_eval.py demo --split research --design focal --comparison stage_assignment
python3 workflow_eval.py plan
python3 -m unittest
python3 benchmark.py demo
```

For a live run, use model IDs with structured output support and set `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` for each provider you use. The plan command previews the case and condition counts before any model calls. The illustrated case has seven trajectories and needs 21 candidate calls plus seven judge calls at the default settings. See the [experiment design](experiment.md).[^repository-docs]

```sh
python3 workflow_eval.py plan --case bookstore-idea
python3 workflow_eval.py run --case bookstore-idea \
  --model "openai:YOUR_MODEL_ID" --judge "anthropic:YOUR_JUDGE_MODEL_ID" \
  --output results.json
```

A judge is optional. The runner checkpoints candidate attempts in the output JSON as they start and finish. Completed candidates are saved before inline grading begins. Repeat the exact candidate command with `--resume` after fixing a provider or process failure. The runner verifies the code, case file, plan, model, and request settings and reuses completed stages. An in-flight request with an unknown provider outcome can be repeated on resume. Both attempts remain in the trace. The output has a sibling lock file so concurrent commands cannot update the same run. The `--max-output-tokens` and `--judge-max-output-tokens` flags set the limits for the two phases of `run`.[^repository-docs]

```sh
python3 workflow_eval.py grade results.json --judge "anthropic:YOUR_JUDGE_MODEL_ID"
```

Use the same `grade` command to continue after a judge request error. Pass the original judge limit to `--max-output-tokens` if the grading pass used a custom limit. The grade reads the saved candidate and reference fixture, and makes zero candidate calls. Malformed judge outputs stay visible with missing rubric scores. OpenAI's hosted Evals migration guide recommends Promptfoo. The runner exposes its results as JSON for provider integrations.[^repository-docs][^promptfoo-migration]

## Triage pilot diagnostics

Use the `research` split and the `stage_assignment` comparison on the focal design. Each repeat schedules four trajectories and 12 candidate calls. The paired-variant endpoint requires both rollout decisions and both exact eligible sets within an assignment and repeat. It has separate planned and observed group counts alongside citation-based objective scores. The research split contributes one independent family.[^runner-snapshot][^repository-docs]

```sh
python3 workflow_eval.py demo --split research --design focal \
  --comparison stage_assignment --output triage-demo.json
python3 workflow_eval.py handoffs triage-demo.json --output blind-notes.json
python3 workflow_eval.py replay triage-demo.json --plan
python3 workflow_eval.py replay triage-demo.json --output triage-demo-replay.json
```

For a live artifact, export the blind notes with `handoffs RUN.json --output blind-notes.json`. Give the packet to an annotator and have them set each `label` field to `correct`, `missing`, `wrong`, or `conflicting`. Source acknowledgements alone are missing. An incorrect value, source, or unit is wrong. Incompatible claims about the same replication are conflicting. The packet interleaves six frozen examples with the observed handoffs. Leave uncoded items as null. The reporter checks that the submitted notes match the exported notes and records availability, label coverage, calibration agreement, case-family contrasts, and the outcome cross-tab.[^repository-docs]

```sh
python3 workflow_eval.py handoffs RUN.json --labels labeled-notes.json --output handoff-report.json
```

Run `replay RUN.json --plan` to inspect the scheduled model requests and exclusions. Both treatments derive their notes from the saved fixture evidence. Review the omitted input for equivalent mentions of the R2 result. Each eligible context has two candidate calls with the source run's model and limits. Run `replay RUN.json --output REPLAY.json` to execute and add `--resume` after an interruption. The summary reports exact action and shortlist success for expected changes and expected stability, along with coverage. The omitted condition accepts continuing the pilot with T11 as the only verified qualifying change.[^repository-docs]

Resource summaries tally measured request durations and provider-reported token fields by model for each phase. Each token total includes its reporting coverage. Record the resolved model and stop reason where available. For a finished parallel trajectory, critical-path call time is the longer of the two successful worker durations plus the final duration. This call-time measure excludes checkpoint overhead and time between attempts.[^repository-docs]

## Observed checks

The snapshot records passing scripted runs for 42 quick, 66 focal, 330 screen, 48 hierarchy, 42 context-building, 40 context calibration, and four research stage-assignment trajectories. Regression tests cover fixed final requests, per-pass fact fidelity, paired scores with missing variants, goal layout isolation, blind labeling, controlled replay, recovery, and mocked provider usage. The support desk snapshot records 88 scripted simulator trajectories. The [paper plan](paper.md) calls for held-out model runs before performance claims.[^runner-snapshot][^repository-docs]

[^runner-snapshot]: [Runner snapshot](runner-snapshot.json).
[^repository-docs]: The benchmark project's README, protocol, runner, and model client.
[^anthropic-evals]: [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents).
[^openai-skill-evals]: [Testing Agent Skills Systematically with Evals](https://developers.openai.com/blog/eval-skills).
[^promptfoo-migration]: [Moving from OpenAI Evals to Promptfoo](https://developers.openai.com/cookbook/examples/evaluation/moving-from-openai-evals-to-promptfoo).

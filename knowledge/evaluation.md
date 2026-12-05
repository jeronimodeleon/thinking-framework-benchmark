---
type: Playbook
title: Evaluation and reproducibility
description: Describes scoring, scripted checks, and commands for running the benchmark.
status: draft
tags: [evaluation, rubric, reproducibility]
generated: { by: "codex/gpt-6", at: "2026-12-05T18:55:22Z" }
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
- **Process** Record specialist selection, evidence exposures, stage outputs, and latency. Provider request errors stop the batch and the runner saves attempted trials with explicit planned and completed counts. A judge request error preserves the candidate's response.[^repository-docs]
- **Comparison** Form each contrast from matched case and repeat results within all its required arms. Average repeats within cases and variants within base families, then weight families equally. Report matched coverage for each endpoint and retain the planned denominator after interruptions.[^repository-docs]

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

A judge is optional. The runner records answers, stage traces, routing and objective checks, plan and source hashes, request limits, and effect estimates. OpenAI's hosted Evals migration guide recommends Promptfoo. The local runner exposes results as JSON for a future provider integration.[^repository-docs][^promptfoo-migration]

## Observed checks

The snapshot records passing scripted runs for 42 quick, 66 focal, and 294 screen trajectories in the default split, and four stage-assignment trajectories in the research split. The scripted judge checks execution and grade formatting. Regression tests cover the certificate and replication counterfactuals, inaccessible citations, item omissions and extras, constrained plans, case-family weighting, screen coverage, and interrupted runs. The support desk snapshot records 88 scripted simulator trajectories. The [paper plan](paper.md) calls for held-out model runs before performance claims.[^runner-snapshot][^repository-docs]

[^runner-snapshot]: [Runner snapshot](runner-snapshot.json).
[^repository-docs]: The benchmark project's README, protocol, runner, and model client.
[^anthropic-evals]: [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents).
[^openai-skill-evals]: [Testing Agent Skills Systematically with Evals](https://developers.openai.com/blog/eval-skills).
[^promptfoo-migration]: [Moving from OpenAI Evals to Promptfoo](https://developers.openai.com/cookbook/examples/evaluation/moving-from-openai-evals-to-promptfoo).

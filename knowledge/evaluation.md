---
type: Playbook
title: Evaluation and reproducibility
description: Describes scoring, scripted checks, and commands for running the benchmark.
status: draft
tags: [evaluation, rubric, reproducibility]
generated: { by: "codex/gpt-6", at: "2026-12-01T15:02:44Z" }
sources:
  - id: runner-snapshot
    resource: /runner-snapshot.json
    title: Source fingerprints, plan counts, and scripted output
  - id: repository-docs
    resource: Benchmark project README.md PROTOCOL.md and model_api.py
    title: Local benchmark usage and model adapter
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

- **Outcome** The optional judge reads the task, all case evidence, the rubric, and the final answer. It marks each criterion true or false. The score is the share of criteria satisfied. Model identity, assigned guides, condition labels, and stage traces stay out of the judge request.[^repository-docs]
- **Process** Code checks the selected specialist against the expected route. The runner records the stage outputs, evidence IDs, final answer, and latency. The [methodology audit](methodology-audit.md) documents the check to add for whether cited evidence was visible on the chosen route.[^repository-docs]
- **Comparison** The CLI reports completed and graded counts and computes differences on trials with grades in both arms. Before a confirmatory run, specify how to handle invalid candidate outputs and missing grades. Test the rubric with known answers and calibrate its judge against blind human ratings.[^repository-docs][^anthropic-evals]

## Support desk simulator

The grader divides true urgent tickets answered by their 15-minute deadline by all true urgent tickets with deadlines before the 120-minute horizon. It tracks staffing violations and borrowed staff-minutes. A development pass requires at least 90% on-time urgent service, coverage of billing, compliance with the staff cap, and a valid decision. The report also includes the share of cases that pass every repeat.[^repository-docs][^anthropic-evals]

## Run the benchmark

Run from the benchmark project root with Python 3.10 or later. The scripted checks use the standard library and bundled fixtures, so they can run offline.[^repository-docs]

```sh
python3 workflow_eval.py demo
python3 workflow_eval.py demo --design focal
python3 workflow_eval.py demo --design screen
python3 workflow_eval.py plan
python3 benchmark.py demo
```

For a live run, use model IDs with structured output support and set `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` for each provider you use. The plan command previews the case and condition counts before any model calls. The illustrated case has seven trajectories and needs 21 candidate calls plus seven judge calls at the default settings. See the [experiment design](experiment.md).[^repository-docs]

```sh
python3 workflow_eval.py plan --case bookstore-idea
python3 workflow_eval.py run --case bookstore-idea \
  --model "openai:YOUR_MODEL_ID" --judge "anthropic:YOUR_JUDGE_MODEL_ID" \
  --output results.json
```

A judge is optional. With the judge omitted, the runner writes answers, stage traces, and deterministic route checks. The JSON records case and condition IDs and hashes of the input files. OpenAI's hosted Evals migration guide recommends Promptfoo. The local runner already produces reviewable results and can be wrapped as a provider in a later integration.[^repository-docs][^promptfoo-migration]

## Observed checks

The snapshot records passing scripted runs for 35 quick, 55 focal, and 245 screen trajectories. The scripted workflow judge marks every criterion false, so these runs verify execution and grade formatting. A separately recorded 88-trajectory scripted simulator run matches the current simulator and input fingerprints. The [paper plan](paper.md) calls for held-out model runs before making performance claims.[^runner-snapshot][^repository-docs]

[^runner-snapshot]: [Runner snapshot](runner-snapshot.json).
[^repository-docs]: The benchmark project's README, protocol, runner, and model client.
[^anthropic-evals]: [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents).
[^openai-skill-evals]: [Testing Agent Skills Systematically with Evals](https://developers.openai.com/blog/eval-skills).
[^promptfoo-migration]: [Moving from OpenAI Evals to Promptfoo](https://developers.openai.com/cookbook/examples/evaluation/moving-from-openai-evals-to-promptfoo).

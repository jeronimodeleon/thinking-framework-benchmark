---
type: Research Project
title: Benchmark overview
description: Defines the research question, project constraints, and current implementation.
status: draft
tags: [benchmark, thinking-frameworks, agent-orchestration]
generated: { by: "codex/gpt-6", at: "2026-12-05T18:55:22Z" }
sources:
  - id: project-discussion
    resource: Author and assistant discussion about the Human Thinking Frameworks benchmark
    title: Benchmark requirements and decisions
  - id: book
    resource: https://www.amazon.com/dp/B0GGGY9YZV
    title: Human Thinking Frameworks book listing supplied by the author
  - id: runner-snapshot
    resource: /runner-snapshot.json
    title: Benchmark configuration and scripted checks
---

The project asks whether giving an AI agent a human thinking framework improves its decisions on a fixed workflow. It also asks whether a pair performs differently when the order changes, and whether the effect depends on the model or its reasoning effort. The project began with the author's book *Human Thinking Frameworks*. The framework cards in the starter kit use working definitions from the discussion. Their wording and scope remain to be reviewed against the book.[^project-discussion][^book]

Each condition receives the same case, evidence, workflow, and outcome criteria. The guides supplied to the agent change across conditions. The cases use local fixtures and preserve actual orchestration, including role handoffs, parallel calls, and revision after feedback. The first study uses fictional data and immediately scorable tasks, including investment screening, business ideation, and research. See the [experiment design](experiment.md) and [business workflow suite](workflows.md).[^project-discussion]

## Current implementation

- `workflow_eval.py` runs six default development cases across four orchestrations and two research variants in an optional split. It supports one generic control and twelve draft framework cards. It grades closed decisions, evidence access, and eligible finding sets in code, records stage traces, and can use an optional rubric judge.[^runner-snapshot]
- `benchmark.py` runs a separate support desk simulator with eight local cases and deterministic scoring of service and staffing outcomes.[^runner-snapshot]
- The scripted workflow checks completed 42 quick, 66 focal, and 294 screen trajectories. The dataset for performance conclusions will come from model runs on a held-out suite. See [evaluation and reproducibility](evaluation.md).[^runner-snapshot]

## Proposed study expansion

Build out ten business workflows that include customer service and sales. Add a compact model and a stronger model, then vary reasoning effort on the same stronger model where supported. Select and freeze the primary comparisons before evaluating a holdout. The [model comparison](models.md) and [paper plan](paper.md) record the proposed design and evidence needed for publication.[^project-discussion]

[^project-discussion]: Benchmark requirements and decisions from the project discussion.
[^book]: [Human Thinking Frameworks book listing](https://www.amazon.com/dp/B0GGGY9YZV).
[^runner-snapshot]: [Runner snapshot](runner-snapshot.json).

---
type: Experiment Protocol
title: Model comparison
description: Specifies comparisons of compact models, stronger models, and reasoning effort.
status: draft
tags: [models, reasoning-effort, cost]
generated: { by: "codex/gpt-6", at: "2026-12-01T15:02:44Z" }
sources:
  - id: runner-snapshot
    resource: /runner-snapshot.json
    title: Current runner and model client fingerprints
  - id: project-discussion
    resource: Author and assistant discussion about model capacity and reasoning effort
    title: Proposed model comparison
  - id: skillsbench
    resource: https://arxiv.org/abs/2602.12670v4
    title: SkillsBench Benchmarking How Well Agent Skills Work Across Diverse Tasks
  - id: agents-that-matter
    resource: https://arxiv.org/abs/2407.01502
    title: AI Agents That Matter
---

The first model comparison examines whether framework guidance changes performance differently for a compact model and a more capable model. It also tests the effect of reasoning effort within a fixed model checkpoint. Specific model IDs and effort settings remain to be selected.[^project-discussion]

| Configuration | Purpose |
| --- | --- |
| Compact model at its ordinary setting | Estimate framework lift for a low-cost candidate. |
| More capable model at a lower supported effort | Establish the improvement associated with a different model configuration. Match model family and effort where feasible. |
| The same more capable model at higher effort | Estimate the effect of changing effort while holding the checkpoint fixed. |

Use the same cases and workflows for every configuration. Pin the candidate checkpoint, prompts, tool budgets, and judge. Estimate each configuration's paired lift over its own generic baseline and compare those lifts. SkillsBench reports that supplied procedural skills have different effects across model and harness configurations. Use token usage, latency, and cost to characterize those configurations alongside quality. The [evaluation playbook](evaluation.md) gives the scoring inputs.[^project-discussion][^skillsbench][^agents-that-matter]

The workflow runner accepts OpenAI or Anthropic model IDs and records request limits, resolved model IDs, stop reasons, reported token usage, and latency where available. It summarizes candidate and judge resources independently and records token reporting coverage. A shared call cap can allow different computation across models. The same-model effort comparison requires an explicit effort option in the model client.[^runner-snapshot][^project-discussion][^agents-that-matter]

One case per business workflow, seven quick conditions, and three configurations would give 210 trajectories at one repeat. That is a proposed screening size. The default six-case plan and its run counts appear in the [experiment design](experiment.md). Add independently authored cases within each business workflow before drawing broader model conclusions.[^runner-snapshot][^project-discussion]

[^runner-snapshot]: [Runner snapshot](runner-snapshot.json).
[^project-discussion]: Proposed model comparison from the project discussion.
[^skillsbench]: [SkillsBench v4](https://arxiv.org/abs/2602.12670v4).
[^agents-that-matter]: [AI Agents That Matter](https://arxiv.org/abs/2407.01502).

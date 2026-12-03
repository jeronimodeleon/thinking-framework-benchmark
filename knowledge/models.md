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
    resource: https://arxiv.org/abs/2602.12670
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

Use the same case and workflow for every configuration. Pin the candidate checkpoint, prompts, tool budgets, and judge. Report each model's generic baseline and its paired lift with every supplied guide or pair. Compare those lifts between configurations. Record latency, actual token use when available, and cost alongside quality. SkillsBench found that supplied procedural skills could let smaller models match some larger models, which motivates testing this question with thinking frameworks. The [evaluation playbook](evaluation.md) gives the scoring inputs.[^project-discussion][^skillsbench][^agents-that-matter]

The current workflow runner accepts OpenAI or Anthropic model IDs and records candidate latency. The same-model effort comparison requires an explicit effort option in the model client. Token and cost collection for the workflow runner is proposed. These changes should be made before measuring a cost or effort effect.[^runner-snapshot][^project-discussion]

One case per business workflow, seven quick conditions, and three configurations would give 210 trajectories at one repeat. That is a proposed screening size. The current five-case suite and its run counts appear in the [experiment design](experiment.md). Add independently designed cases within each business workflow before drawing broader model conclusions.[^runner-snapshot][^project-discussion]

[^runner-snapshot]: [Runner snapshot](runner-snapshot.json).
[^project-discussion]: Proposed model comparison from the project discussion.
[^skillsbench]: [SkillsBench](https://arxiv.org/abs/2602.12670).
[^agents-that-matter]: [AI Agents That Matter](https://arxiv.org/abs/2407.01502).

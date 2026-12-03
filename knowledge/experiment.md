---
type: Experiment Protocol
title: Experiment design
description: Defines the matched conditions, primary comparisons, and run counts.
status: draft
tags: [experiment-design, framework-order, matched-cases]
generated: { by: "codex/gpt-6", at: "2026-12-01T15:02:44Z" }
sources:
  - id: runner-snapshot
    resource: /runner-snapshot.json
    title: Executable run plans and completed scripted checks
  - id: project-discussion
    resource: Author and assistant discussion about controlled comparisons in the benchmark
    title: Agreed matching and ordering design
  - id: checklist
    resource: https://aclanthology.org/2020.acl-main.442/
    title: Beyond Accuracy Behavioral Testing of NLP Models with CheckList
  - id: order-of-addition
    resource: https://doi.org/10.1093/biomet/asz025
    title: Design of order-of-addition experiments
  - id: paired-evaluation
    resource: https://aclanthology.org/P18-1128/
    title: The Hitchhiker’s Guide to Testing Statistical Significance in NLP
---

Replay every condition on the same cases. Hold the public task, evidence, permitted actions, workflow, model configuration, and rubric fixed within each comparison. Use fresh model calls. Evidence exposed by a route choice and work products produced by earlier stages can differ because the agent takes different actions.[^project-discussion]

## Guide placement

Let G denote generic guidance and A and B two framework cards from the [framework library](frameworks.md). In two-stage cases the first card guides the provisional step and the second guides the final decision. The first card goes to both workers in parallel research. In review and revision, the intermediate reviewer has the same instructions across conditions. The final stage sees the prior work products and its assigned guide. The [workflow suite](workflows.md) maps these slots to roles.[^runner-snapshot][^project-discussion]

| Question | Matched comparison |
| --- | --- |
| Does a guide help in a given position? | Compare A → G or G → A with G → G. |
| Does a pair add value? | Compare A → B with A → G and G → B, then with A → A and B → B. |
| Does stage assignment matter? | Compare A → B with B → A. |
| Does staged delivery help? | Compare the mean of the two staged orders with the mean of the two joint display orders within each case. |

G is an active control written in the same format as the framework cards. The order result describes the effect of swapping which guide is supplied to the early and final stages. The stages can play different roles. In parallel research, the early guide is supplied to two workers and the final guide is supplied to one. In the joint arms, both guides are supplied to the first stage and the final stage gets the common instructions and handoffs, with an empty guide list.[^runner-snapshot]

To estimate gain beyond additive single-placement effects on the chosen score, calculate `score(A → B) - score(A → G) - score(G → B) + score(G → G)` for each matched case and repeat. Choose the primary comparison before opening the holdout. The [methodology audit](methodology-audit.md) describes the analysis and grader prerequisites.

## Executable workflow plans

These counts use one repeat of each of the five local cases. The expected judge call count equals the number of completed trajectories if judging is enabled.[^runner-snapshot]

| Mode | Composition | Conditions | Trajectories | Candidate calls |
| --- | --- | ---: | ---: | ---: |
| Quick | One generic baseline, four single placements, and both orders of the focal pair | 7 | 35 | 84 |
| Focal | Quick with two same-card repeats and two joint display orders | 11 | 55 | 132 |
| Screen | One generic baseline, twenty-four single placements, and twenty-four ordered pairs from twelve selected pairs | 49 | 245 | 588 |

The support desk is a separate runnable track. Its eight cases form four base groups and its focal pair is Bayesian updating and reversibility. The focal simulator plan has 88 trajectories at one repeat.[^runner-snapshot]

## Confirmation

Use development cases to check assumptions about task difficulty and grade stability. A decisive fact should change the appropriate choice while an incidental rename should preserve it. Keep variants of a base case together when making held-out splits. Before collecting confirmatory results, lock the primary contrast, the minimum meaningful difference, the grade, and any acceptable change in guardrail violations. Pair runs by case, model configuration, and repeat. Use the case family as the unit for uncertainty. Repeats measure run variability within a case family.[^checklist][^paired-evaluation][^project-discussion]

For longer sequences, limit the initial search to selected combinations. A selected triple has six possible orders. Compare it with a three-pass control that uses the best pair plus generic guidance in the remaining pass. Use balanced samples of positions and pairwise orders when testing longer sequences.[^order-of-addition][^project-discussion]

[^runner-snapshot]: [Runner snapshot](runner-snapshot.json).
[^project-discussion]: Agreed matching and ordering design from the project discussion.
[^checklist]: [CheckList](https://aclanthology.org/2020.acl-main.442/).
[^order-of-addition]: [Design of order-of-addition experiments](https://doi.org/10.1093/biomet/asz025).
[^paired-evaluation]: [Paired evaluation methods](https://aclanthology.org/P18-1128/).

---
type: Research Review
title: Adversarial review of goal hierarchy and framework guidance
description: Five reviews of the proposed goal layout experiment, with scripted probes and a revised pilot design.
status: draft
tags: [experiment-design, goal-hierarchy, agent-orchestration, evaluation]
generated: { by: "codex/gpt-6", at: "2026-12-09T05:39:23Z" }
sources:
  - id: runner
    resource: https://github.com/jeronimodeleon/thinking-framework-benchmark/blob/9275a86443d5f970b2ddd199b7f873a7bd5f834f/workflow_eval.py
    title: Workflow runner at the reviewed revision
  - id: analysis
    resource: https://github.com/jeronimodeleon/thinking-framework-benchmark/blob/9275a86443d5f970b2ddd199b7f873a7bd5f834f/workflow_analysis.py
    title: Contrast planner and matched estimators
  - id: replay
    resource: https://github.com/jeronimodeleon/thinking-framework-benchmark/blob/9275a86443d5f970b2ddd199b7f873a7bd5f834f/workflow_diagnostics.py
    title: Handoff annotation and replay at the reviewed revision
  - id: flow
    resource: https://books.google.com/books/about/Flow.html?id=epmhVuaaoK0C
    title: "Flow: The Psychology of Optimal Experience"
  - id: transformer
    resource: https://arxiv.org/abs/1706.03762
    title: Attention Is All You Need
  - id: formatting
    resource: https://arxiv.org/abs/2310.11324
    title: Quantifying Language Models' Sensitivity to Spurious Features in Prompt Design
  - id: position
    resource: https://aclanthology.org/2024.tacl-1.9/
    title: "Lost in the Middle: How Language Models Use Long Contexts"
  - id: checklist
    resource: https://aclanthology.org/2020.acl-main.442/
    title: "Beyond Accuracy: Behavioral Testing of NLP Models with CheckList"
  - id: paired
    resource: https://arxiv.org/abs/2411.00640
    title: Adding Error Bars to Eval
  - id: openai-pricing
    resource: https://developers.openai.com/api/docs/pricing
    title: OpenAI standard API pricing
  - id: anthropic-pricing
    resource: https://platform.claude.com/docs/en/about-claude/pricing
    title: Claude API pricing
---

Five AI reviewers independently challenged the proposal from the perspectives of theory, causal identification, scenario scoring, statistics and cost, and runner reproducibility. They reviewed the proposed experiment and repository revision `9275a86`. The existing 20 regression tests passed. The additional probes used scripted responses and establish runner behavior. Model performance on the goal layout experiment remains to be measured.[^runner][^analysis]

## Findings reproduced offline

| Finding | Observation and consequence |
| --- | --- |
| Layout labels can collapse the treatment | Duplicating 11 focal arms under flat and nested labels generated 22 nominal conditions. Contrast construction retained the 11 nested arm IDs because it keys on guide slots. Adding goal metadata and layout labels alone produced identical requests and schemas at all three triage stages. Include goal layout in prompt rendering and contrast construction. |
| Candidate layout can reach the grader | Rewriting the case task changed the judge's task with a fixed candidate answer. Render candidate prompts separately and grade both layouts against the canonical task and rubric. |
| Source exposure can earn credit without handoff support | Correct decisions and sets with both citation IDs passed all four triage trajectories when the R1 note supplied no usable result. The source access check uses records seen anywhere in the trajectory. Use delivered source, entity, and fact checks for evidence-transfer claims. |
| Replay can preserve the omitted fact or lack a prerequisite | The overlap screen admitted an R1 paraphrase of the R2 result across two sentences. It also admitted an R1 note containing no initial trial evidence while still expecting T11 on the shortlist. Audit the complete omitted input and verify the unchanged prerequisites. |
| Variant loss can change a contrast | Two variant effects of +1 and −1 averaged to zero. Removing one nested-arm outcome raised the estimate to +1 with the same single-family count and one of two matched variants. Report complete matched groups and sensitivity to unresolved outcomes. |

These probes cover planned contrasts, candidate and judge requests, the structured outcome grader, and the controlled replay inputs.[^runner][^analysis][^replay]

## Four-arm development study

The runner implements this design as `--design hierarchy` with six matched families and a common canonical judge task. The scripted review findings refer to the earlier revision identified in the source list. [Current study plan](experiment.md#goal-layout-study), [Offline verification](runner-snapshot.json)

Encode one canonical specification per case with the global objective, priority and prerequisite relationships, stage responsibilities, allowed actions, and escalation rules. Render it as peer statements or nested goals in the same candidate request field. Use identical explicit precedence, duties, evidence, and feedback in both versions. Match placement, statement order, repetition, and approximate token length. Preserve the serialized requests and test that the judge receives the same canonical task, evidence, and rubric for a fixed answer.[^runner][^formatting]

| Goal representation | Active generic control | Fixed framework assignment |
| --- | --- | --- |
| Flat | G → G | A → B |
| Nested | G → G | A → B |

Freeze the guide pair and its role assignment before the study. Run all four conditions on each case variant with fresh requests and a pinned model configuration. Keep the guide slots and output limits matched. Record prompt length by stage. The primary contrast is nested minus flat in the generic arms. A family and repeat pass when the agent chooses the exact valid action in both variants. A correct response must preserve authorized action when goals align and respect the governing constraint when they conflict. Report conflict-case errors and unnecessary deferrals as separate diagnostics. The statistical review proposed a conflict-only primary score. The paired endpoint also tests whether a treatment preserves appropriate action on the aligned case.[^analysis][^checklist][^paired]

Estimate guide lift against the generic arm within each format. The difference between those lifts estimates a format-by-guide interaction for the chosen assignment. Position-matched single-guide controls are required to estimate the components' contributions. For placement experiments, match how often each card is presented. The existing triage swap sends the early guide to two workers and the late guide to one decision stage.[^runner][^analysis]

## Scenario checks

Use closed decisions that can be graded from fictional records. Each row describes one illustrative family. Author independent families with their own governing rules and evidence, then keep related variants together when splitting development and confirmation.[^checklist]

| Domain | Evidence change and reference action |
| --- | --- |
| Customer support | Settled orders qualify for a direct refund through day 30. Changing the elapsed time from 30 to 31 days changes the correct action from refund to exception review. |
| Sales | One contact slot goes to the highest-value consenting lead. Withdrawing the preferred lead's consent changes the correct choice from lead A to the eligible lead B. |
| Invoice approval | Verified lines can be paid and pending lines are held. Changing the $400 line's receipt from verified to pending reduces the authorized payment from $1,000 to $600. |

Include cases with lawful actions on both sides of a tradeoff. For example, offer an eight-minute action costing $12 and a 24-minute action costing $1. Reverse the declared time-versus-cost priority in a matched case. Render each priority in both prompt formats. Check that a cosmetic rename or shuffled option position preserves the correct action and that missing evidence triggers a specified verification step. Validate the fixtures with a reference policy and scripted shortcuts that always act, always defer, choose the first option, or optimize only the local metric.[^checklist]

Score the exact action, target, or amount in code. Track hard-constraint violations, unnecessarily deferred lawful actions, and handoff facts separately. A handoff measure can check whether the required source, entity, and value reached the final request. Claims about what an action accomplishes can be verified by applying the decision in a local simulator and checking the state change.[^runner][^replay]

## Sample and run budget

Start with an offline acceptance check on two paired variants. For a three-call workflow, the four arms produce eight trajectories and 24 scripted calls. Check that request changes match the assigned factor and objective references remain fixed. Inject known outcomes to verify the primary contrast and interaction. Force an interruption and verify that the assigned treatment and completed workers survive resumption. The existing triage variants can exercise the runner before the first independent scenario families are ready.[^runner][^analysis]

| Proposed study | Families | Trajectories | Candidate calls | Candidate estimate | Optional judge |
| --- | ---: | ---: | ---: | ---: | ---: |
| One model, one repeat | 6 | 48 | 144 | $0.78 on GPT‑6.2 Sol | $0.17 |
| Two models, three repeats each | 6 | 288 | 864 | $2.45 across GPT‑6 Luna and GPT‑6.2 Sol | $1.04 |

The forecast assumes two variants per family, three candidate calls per trajectory, 700 input and 400 billed output tokens per candidate call, and 800 input and 200 output tokens per Claude Sonnet 5.5 judge call. Fixed-answer scoring can run without a model judge. Update the budget from the first live run's usage and stop reasons.[^openai-pricing][^anthropic-pricing]

Both designs contribute six independent families. Use them to inspect score sensitivity, ceilings, coverage, and between-family variation. Freeze the primary contrast and smallest meaningful effect before drawing a new, family-disjoint confirmation set. Randomize arm order within close-in-time case and repeat blocks. Report family-level differences and planned, completed, and matched counts. Score malformed completions as failures, track persistent transport failures as missing, and report how assigning unresolved binary outcomes to zero or one changes the result. Treat two pinned models as two configurations. A reasoning-effort comparison requires manipulating effort within a checkpoint.[^paired][^runner][^analysis]

## Claims and follow-up tests

*Flow* motivates organizing proximal goals around a purpose and providing feedback in human tasks. This experiment tests explicit priority use in agent decisions with feedback held constant. Self-attention and positional information motivate testing how context design changes behavior. The four arms estimate the effects of the specified prompt renderers and guide assignment. A second meaning-preserving renderer or a matched list-format control would help test whether the result generalizes beyond the chosen typography.[^flow][^transformer][^formatting]

A separate fixed-length placement probe can move the same decisive record among early, middle, and late positions while counterbalancing distractors. Measure evidence extraction and final action separately. This tests whether the layout changes behavioral sensitivity to input position. A neural mechanism claim would require causal interventions in an open-weight model.[^position][^transformer]

Retain the natural handoff analysis for transfer and use replay for sensitivity to an explicitly supplied fact. For a clean replay, provide all other necessary facts in verified, fixed inputs and audit both versions for semantic leakage. Prespecify where a decision should change and where it should stay stable. A mediation study would require a separate intervention on what information crosses the handoff under each assignment.[^replay]

[^runner]: [Workflow runner](https://github.com/jeronimodeleon/thinking-framework-benchmark/blob/9275a86443d5f970b2ddd199b7f873a7bd5f834f/workflow_eval.py).
[^analysis]: [Contrast planner and estimators](https://github.com/jeronimodeleon/thinking-framework-benchmark/blob/9275a86443d5f970b2ddd199b7f873a7bd5f834f/workflow_analysis.py).
[^replay]: [Handoff and replay implementation](https://github.com/jeronimodeleon/thinking-framework-benchmark/blob/9275a86443d5f970b2ddd199b7f873a7bd5f834f/workflow_diagnostics.py).
[^flow]: [Csikszentmihalyi, *Flow*](https://books.google.com/books/about/Flow.html?id=epmhVuaaoK0C), [Nakamura and Csikszentmihalyi, *The Concept of Flow*](https://link.springer.com/chapter/10.1007/978-94-017-9088-8_16).
[^transformer]: [Vaswani et al., *Attention Is All You Need*](https://arxiv.org/abs/1706.03762).
[^formatting]: [Sclar et al. on meaning-preserving prompt formatting](https://arxiv.org/abs/2310.11324).
[^position]: [Liu et al., *Lost in the Middle*](https://aclanthology.org/2024.tacl-1.9/).
[^checklist]: [Ribeiro et al., *CheckList*](https://aclanthology.org/2020.acl-main.442/).
[^paired]: [Miller, *Adding Error Bars to Eval*](https://arxiv.org/abs/2411.00640).
[^openai-pricing]: [OpenAI API pricing](https://developers.openai.com/api/docs/pricing).
[^anthropic-pricing]: [Claude API pricing](https://platform.claude.com/docs/en/about-claude/pricing).

---
type: Experiment Protocol
title: Experiment design
description: Defines the matched conditions, primary comparisons, and run counts.
status: draft
tags: [experiment-design, framework-order, matched-cases]
generated: { by: "codex/gpt-6", at: "2026-12-31T12:45:00Z" }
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
  - id: paired-estimates
    resource: https://arxiv.org/abs/2411.00640
    title: Adding Error Bars to Eval
  - id: prompt-order
    resource: https://arxiv.org/abs/2104.08786v2
    title: Fantastically Ordered Prompts and Where to Find Them
  - id: skills-organization
    resource: https://arxiv.org/abs/2610.08875v2
    title: An Empirical Study of Agent Skills' Downstream Utility
---

Replay every condition on the same cases. Hold the public task, evidence, permitted actions, workflow, model configuration, and rubric fixed within each comparison. Use fresh model calls. Evidence exposed by a route choice and work products produced by earlier stages can differ because the agent takes different actions.[^project-discussion]

## Guide placement

Let G denote generic guidance and A and B two framework cards from the [framework library](frameworks.md). In two-stage cases the first card guides the provisional step and the second guides the final decision. The first card goes to both workers in parallel research. In review and revision, the intermediate reviewer has the same instructions across conditions. The final stage sees the prior work products and its assigned guide. The [workflow suite](workflows.md) maps these slots to roles.[^runner-snapshot][^project-discussion]

| Question | Matched comparison |
| --- | --- |
| Does a guide help in a given position? | Compare A → G or G → A with G → G. |
| Does a pair add value? | Compare A → B with A → G and G → B, then with A → A and B → B. |
| Does stage assignment matter? | Compare A → B with B → A. |
| Does display order matter within a stage? | Compare the two joint display orders. |
| Does delivery policy matter? | Compare the mean of the two staged assignments with the mean of the two joint display orders. |

G is an active control written in the same format as the framework cards. The stage-assignment contrast estimates the effect of exchanging guides across workflow roles. The joint contrast varies the display order within a stage. In the joint conditions the final stage receives common instructions and handoffs. Parallel work uses three guide presentations under staged delivery and four under joint delivery. The delivery contrast therefore incorporates the access and exposure differences between policies.[^runner-snapshot][^prompt-order][^skills-organization]

The [intelligence as a resource review](intelligence-as-a-resource.md) specifies a handoff diagnostic for the stage-assignment contrast on the triage cases.

The runner estimates each direction's interaction on the chosen score scale. The interaction for A → B is `AB - AG - GB + GG`. Its reverse is `BA - BG - GA + GG`. These contrasts use matched arms for each case and repeat. A difference between interactions removes additive stage effects on that scale. The [methodology audit](methodology-audit.md) gives the interpretation and remaining confirmation requirements.[^runner-snapshot]

## Executable workflow plans

These counts use one repeat of each of the six local development cases. The optional judge runs once per completed trajectory.[^runner-snapshot]

| Mode | Composition | Conditions | Trajectories | Candidate calls |
| --- | --- | ---: | ---: | ---: |
| Quick | One generic baseline, four single placements, and both stage assignments of the focal pair | 7 | 42 | 98 |
| Focal | Quick with two same-card repeats and two joint display orders | 11 | 66 | 154 |
| Screen | One generic baseline, twenty-six single placements, and both stage assignments for fourteen selected pairs | 55 | 330 | 770 |

The optional research split has two variants of one case family. Its full focal plan has 22 trajectories and 66 candidate calls at one repeat. Selecting `--comparison stage_assignment` schedules both orders on both variants for four trajectories and 12 candidate calls. Select `pair_gain` or use the full focal plan for claims against the active generic and single-placement controls.[^runner-snapshot]

The support desk is a separate runnable track. Its eight cases form four base groups and its focal pair is Bayesian updating and reversibility. The focal simulator plan has 88 trajectories at one repeat.[^runner-snapshot]

## Fixed-receiver orchestration studies

The [matched orchestration protocol](orchestration.md) uses 40 controlled receiver calls, 240 trajectories over four patterns on the same ten families, and 32 separate stateful trajectories. It keeps the final guide generic. The original quick, focal and screen designs retain their existing stage assignments.

## Context-building study

The hypothesis is that framework-guided extraction and verification increase the amount of correct, decision-relevant evidence in the final agent's input and improve its action. The `context` design adds two sequential context passes before the fixed generic decision stage. The passes receive the same sources and task, and verification also receives the extracted claims. The final agent's evidence consists of the verification packet. [Attention Is All You Need](https://arxiv.org/abs/1706.03762), [Evaluation playbook](evaluation.md#context-building-study)

| Comparison | Guide sequences on the context passes |
| --- | --- |
| Primary effect of the sequence | A → B versus G → G |
| Contribution of each pass | A → B versus A → G and G → B, with the other single placements available for B → A |
| Order | A → B versus B → A |

The default A and B are first principles and inversion. Hold evidence, stage instructions, context budget, candidate model and output limit fixed across arms. The default data contains three matched families on triage replication, refund eligibility, and invoice payment. One model and repeat has 42 trajectories and 126 candidate calls. The primary outcome is exact action and any required finding set on both variants of a family.[^runner-snapshot]

Compare each sequence on matched context recall, decisive-fact correctness, and complete accurate packets after each pass. Paired final-action effects estimate the effect of changing the upstream guide assignment with a fixed decision stage. The relationship between naturally delivered context scores and actions describes an association. Controlled replay isolates the effect of including the replication fact in a standardized packet with the prerequisites fixed. Estimate broader effects on a separate set of independent families after the development pilot.[^paired-estimates]

## Context calibration pilot

Run `context-pilot` to compare first principles followed by inversion with generic guidance in both passes. Use a fixed final model and prompt per case. Randomize family-repeat blocks, variant order within a block, and condition order within each variant. The public calibration set has ten independently authored base cases, each with two variants. This schedules 40 trajectories and 120 candidate calls per model and repeat. [Run commands](evaluation.md#context-calibration-pilot)

The cases cover an address change, quote delegation, a freight surcharge, component substitution, overflow staging, survey eligibility, localization, a simulated portfolio rebalance, venue insurance, and a store test. A single declared fact changes the correct action in each pair. Four variants require verification because a controlling value is unknown. The position of the decisive fact varies across all three source slots and five field slots. The three action positions are correct on seven, six, and seven cases, respectively.

The family succeeds when both variants have the correct action and exact required finding sets. Report both condition rates, framework-only and generic-only wins, ties, and equal-family lift. Report packet-supported actions and decisive-fact delivery as secondary outcomes. Use the calibration run to assess ceiling effects, disagreement between conditions, and operational failures. Prespecify a minimum useful lift and size a separate confirmation set from the observed disagreement and its uncertainty. Repeats sample variability within a family.[^paired-estimates][^checklist]

Run packet interventions on saved calls to assess whether the verifier uses the extraction packet and whether the final agent uses the verified fact. Keep all other receiver inputs fixed. Replays record separate counts for unique inputs, repeated samples, and exclusions. Effects on edited inputs describe sensitivity to the supplied evidence.

## Goal layout study

The `hierarchy` design pairs flat and nested versions of one goal specification with the generic control and a fixed framework assignment. The renderer preserves each statement, its position in the sequence, and the stage that receives it. Indentation encodes the hierarchy. The default assignment is first principles for both source readers and inversion for the final decision. All arms receive the same priorities and task requirements. [Adversarial review](goal-hierarchy-review.md), [Evaluation playbook](evaluation.md)

| Goal layout | Generic guidance | Fixed pair |
| --- | --- | --- |
| Flat | G → G | A → B |
| Nested | G → G | A → B |

**Primary hypothesis.** Under generic guidance, nested presentation increases the fraction of family-repeat groups with correct actions on both the aligned and conflict variants. The conflict variant changes the current controlling fact, and the aligned variant checks that the model still acts when authorized. Report the within-layout change from generic to the framework pair and the difference in those changes as secondary effects. The design estimates the effect of the tested prompt layouts. Use an equivalent second rendering for a broader claim about goal organization. [Adversarial review](goal-hierarchy-review.md)

1. **Verify the harness offline.** An aligned and conflict pair across four arms requires eight trajectories and 24 scripted model calls. Check request differences, canonical grading, expected signs of contrasts, and resumption. The six-family scripted suite extends this to 48 trajectories.[^runner-snapshot]
2. **Run one pinned model at one repeat.** Record the four paired scores, failures, and per-stage token use across the six public development families. This plan has 144 candidate calls and up to 48 judge calls. The working forecast is $0.78 in candidate fees on GPT‑6.2 Sol, plus $0.17 for optional Sonnet 5.5 grading. Replace this estimate with observed usage. [Budget assumptions](goal-hierarchy-review.md#sample-and-run-budget)
3. **Use the development results to size confirmation.** Inspect which families have score ceilings or missing outcomes. Lock the primary contrast, a minimum meaningful effect, and the desired uncertainty before collecting a separate set of independent families. Include cosmetic invariance and unavailable-evidence cases as diagnostic checks. Use a versioned `--case-file` for confirmation. Compare model configurations using the same families and within-model guide lift.[^paired-estimates][^checklist]
4. **Test alternative explanations separately.** Use a second renderer with the same statements to assess sensitivity to formatting. A distinct placement experiment can move the same decision-relevant evidence among positions with total context length held fixed. Use the existing single-guide and stage-assignment controls when estimating component or placement effects. [Claims and follow-up tests](goal-hierarchy-review.md#claims-and-follow-up-tests)

## Confirmation

Use development cases to check task difficulty and grade stability. A decisive fact should change the appropriate choice, and an incidental rename should preserve it. The runner validates that variants of a base case share a split. Before confirmation, lock the primary contrast, endpoint, minimum meaningful difference, model configuration, repeat count, missingness policy, and any guardrail tolerance. Pair within model configuration, case, and repeat. Estimate uncertainty by independent case family. Repeats measure variability within existing cases.[^checklist][^paired-evaluation][^paired-estimates][^project-discussion]

Keep independent confirmation families in a versioned workflow case file with restricted feedback during development. Use `plan --case-file PATH --split confirmation` and the chosen contrast to freeze the schedule, then use the same options in `run`. The saved artifact records the fixture fingerprint and references. Keep that artifact with the confirmation data because its stage requests and reference fields contain case contents. The bundled triage pair is an exploratory check of one family.[^runner-snapshot][^checklist]

For longer sequences, limit the initial search to selected combinations. A selected triple has six possible orders. Compare it with a three-pass control that uses the best pair plus generic guidance in the remaining pass. Use balanced samples of positions and pairwise orders when testing longer sequences.[^order-of-addition][^project-discussion]

[^runner-snapshot]: [Runner snapshot](runner-snapshot.json).
[^project-discussion]: Agreed matching and ordering design from the project discussion.
[^checklist]: [CheckList](https://aclanthology.org/2020.acl-main.442/).
[^order-of-addition]: [Design of order-of-addition experiments](https://doi.org/10.1093/biomet/asz025).
[^paired-evaluation]: [Paired evaluation methods](https://aclanthology.org/P18-1128/).
[^paired-estimates]: [Adding Error Bars to Eval](https://arxiv.org/abs/2411.00640).
[^prompt-order]: [Lu et al. on prompt order](https://arxiv.org/abs/2104.08786v2).
[^skills-organization]: [Cheng et al. on skill organization](https://arxiv.org/abs/2610.08875v2).

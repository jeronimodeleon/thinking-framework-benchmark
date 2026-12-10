---
type: Research Review
title: Research updates from Intelligence as a Resource
description: Synthesizes four reviews of Krier’s preprint into prioritized benchmark updates and experiments.
status: draft
tags: [agent-orchestration, experiment-design, evidence, related-work]
generated: { by: "codex/gpt-6", at: "2026-12-08T23:27:27Z" }
sources:
  - id: krier
    resource: https://arxiv.org/html/2612.04545v1
    title: Intelligence as a Resource
  - id: cooperbench
    resource: https://arxiv.org/abs/2601.13295
    title: "CooperBench: Why Coding Agents Cannot be Your Teammates Yet"
  - id: organizing
    resource: https://arxiv.org/abs/2611.05417
    title: Organizing Intelligence
  - id: cognitive
    resource: https://arxiv.org/abs/2605.28405
    title: "Measuring Progress Toward AGI: A Cognitive Framework"
  - id: runner
    resource: https://github.com/jeronimodeleon/thinking-framework-benchmark/blob/1647e2faa60effd099fead2763b0ba0d8cb8e571/workflow_eval.py
    title: Workflow runner at the revision used in the review probes
  - id: cases
    resource: https://github.com/jeronimodeleon/thinking-framework-benchmark/blob/1647e2faa60effd099fead2763b0ba0d8cb8e571/data/workflow_cases.json
    title: Triage cases and outcome criteria
  - id: snapshot
    resource: /runner-snapshot.json
    title: Existing scripted verification and source fingerprints
---

Four independent AI reviews examined the full arXiv v1 preprint and the benchmark at revision `1647e2f`. They covered source claims, measurement, experiment design, and harness reliability. Krier's conceptual proposal treats AI as composed services whose roles, context, permissions, and interfaces shape system behavior. The benchmark can test a narrower claim about how assigning named guides changes the information passed between stages and the decisions produced under a specified configuration. Sections 1.2–2 motivate the unit of evaluation, sections 3.1–3.2 motivate coordination comparisons, and sections 4.4–6 motivate explicit permissions, independent checks, and auditable development.[^krier][^organizing]

The guide-placement study holds model configuration, case, initial evidence, role instructions, workflow, permitted actions, and call budget fixed. Its estimates apply to these specified roles and guide texts. Observable notes and choices support claims about evidence transfer and performance. Claims about the model's internal mechanisms or large-scale collective capability require different evidence.[^krier][^cognitive]

## Findings verified before implementation

- **Evidence transfer.** For the below-threshold triage variant, a scripted correct response passed the current objective check with four different R2 notes. The notes supplied the correct value, acknowledged the source only, supplied the wrong value, or contained conflicting values. The final stage receives worker notes with an empty original evidence packet. Citation access is computed over the union of sources seen in the workflow.[^runner][^cases]
- **Partial traces.** A scripted request error in the first parallel worker left the successful sibling's call out of the saved trace. A scripted judge request error preserved the first completed candidate and stopped the other three scheduled candidates. These are observable failure modes to cover before large runs.[^runner]
- **Focal schedule.** The current research split contains two variants of one case family. A stage-assignment plan produces four trajectories and 12 planned candidate calls per repeat. The existing runner saves its plan, input and source hashes, candidate timing, outcomes, and matched coverage.[^runner][^snapshot]

## Implemented pilot

The runner records each stage request and response, checkpoints parallel workers independently, and grades saved candidates in a separate pass. The triage pilot scores success across both variants and exports a blinded handoff packet with six calibration examples. Controlled replay uses each saved final-stage configuration with notes derived from both registers, then varies the presence of the R2 gain. A versioned local case file can supply independent confirmation families. Scripted checks establish the scoring and recovery behavior. The first live pilot and confirmation remain to be run. [Evaluation playbook](evaluation.md), [Experiment design](experiment.md), [Runner snapshot](runner-snapshot.json)

## First pilot

1. **Specify the workflow configuration.** Record each stage's role, guide and model, visible evidence, carried state, permitted actions, output schema, and request limit. Keep this configuration and the grader fixed across the guide comparisons. A reviewer should be able to reconstruct the inputs and duties of each stage from the versioned plan and trace.[^krier][^runner]
2. **Score the decisive fact at the handoff.** In the notes delivered to the final stage, look for the linked record R2, intervention T12, the replication result, and the correct value in percentage points. Label the fact correct, missing, wrong, or conflicting. Report which worker received R2 and whether the final stage received the fact. Record stage failures as unavailable observations. The fact is one diagnostic item in the triage cases.[^krier][^runner][^cases]
3. **Keep the exact decision endpoint and add a paired-variant check.** At five points, the correct list is T11 and T12 and the action is expand. At four points, the correct list is T11 and the action is continue the pilot. Check both expected lists and actions within each condition and repeat. Report omissions and extra items. An always-expand or always-continue policy scores 50% on the decision at the case level and 0% on the paired decision check.[^cases]
4. **Validate the handoff grader independently.** Use saved notes and a frozen reference with assignment labels and final outcomes withheld. Check known correct, omitted, misattributed, wrong-unit, and contradictory examples before grading. Report disagreements and matched coverage. Keep the final-answer judge on the existing final answer and reference evidence. Human coding of these notes adds zero model calls.[^krier][^runner]
5. **Name the effect and count guide exposure.** A → B versus B → A exchanges stage assignments under this workflow. The early guide goes to two parallel workers and the late guide goes to one decision stage. Record the presentations and rendered prompt lengths. Use the joint display-order arms to study order within a prompt. Keep generic guidance as the active baseline for lift claims.[^krier][^runner][^snapshot]

## Before scaling or opening the holdout

6. **Preserve every stage attempt.** Record successful, failed, and unstarted stages explicitly. Collect both parallel worker outcomes when either request fails. Verify that a successful sibling remains visible when the other worker fails in either order. Keep planned denominators alongside completion and grade coverage.[^krier][^runner]
7. **Checkpoint candidates and make grading resumable.** Save candidate trajectories as they finish, keyed by the frozen plan, case, condition, and repeat. Allow the reference judge to grade those artifacts independently. Test interruptions, a judge failure, and a bounded retry of a transient provider failure. Reanalysis should retain the original candidate and trial identity.[^krier][^runner]
8. **Measure actual resource use.** Add available provider-reported model, input, output, cache and reasoning token usage, termination status, and stage timings. Record output limits and effort settings. Report critical-path latency for parallel work and the total cost across calls. Report candidate and judge cost independently. The scheduling seed specifies trial order.[^krier][^runner]
9. **Test genuinely incomplete evidence.** Add a matched variant where the controlling result is unavailable and a request for verification or deferral is an accepted action. Freeze that criterion before evaluating. A known four-point result and an unavailable result carry different evidence. A related conflict case can test source precedence or verification when two records make incompatible claims about the same trial.[^krier][^cases]
10. **Check proposed and executed actions.** Use the support desk simulator to record an agent's recommendation, the allowed action, any block or fallback, and the observed state change. Score valid completion alongside service and staffing constraints. Test the recovery rule with scripted missing and malformed inputs.[^krier][^snapshot]
11. **Add independent families and invariance checks.** Build families where the controlling fact concerns eligibility, source quality, or a constraint. Pair a change that should alter the decision with a superficial rename or equivalent wording that should preserve it. Count independent case families when sizing the confirmation study. The two threshold variants contribute one family.[^krier][^cognitive][^cases]
12. **Freeze the confirmation and protect its feedback.** After development, specify the primary contrast and endpoint, model configuration, smallest meaningful difference, repeat count, failure policy, and case-family analysis. Keep held-out families outside the development agent's feedback loop. Analyze paired case-family effects with uncertainty when the independent family count supports it. Report objective success, handoff correctness, precision and recall, and coverage as distinct endpoints.[^krier][^cognitive][^snapshot]

## Follow-up experiments

13. **Replay the final stage with controlled notes.** For each saved context, construct both notes from the source registers and compare the correct T12 fact with an otherwise equivalent version where the fact is absent. Preserve the other prerequisite facts, final guide, model, and final-stage instructions. Check that the omitted value has no other occurrence in the replay input. Predefine how uncertainty is scored in the incomplete condition. The natural handoff and outcome cross-tab describes an association. The standardized replay estimates the effect of supplying the fact in the tested context.[^krier][^runner][^cases]
14. **Test an exposure-matched role swap.** Give the R1 worker the generic guide in both arms, then swap A and B between the R2 worker and the final decision stage. Each focal guide is presented once per trial. A later role-fit test can assign different guides to the two workers while holding the decision stage generic. Match the source assignments and exposure counts to compare the two worker mappings.[^krier][^organizing]
15. **Test incremental and joint contributions with the appropriate controls.** Use `pair_gain` for comparison against the generic baseline and position-matched single guides. Use repeated-card arms to test the value of mixing two guides. Estimate `AB − AG − GB + GG` on the prespecified score to quantify interaction. The existing staged-versus-joint comparison includes differences in how often and where each guide appears.[^runner][^snapshot]
16. **Compare model tiers in a fixed workflow.** Use each model's paired lift over its own generic baseline. Pin the available settings and compare actual usage and stop rates. When testing effort, vary it within one checkpoint. Study a stronger worker versus a stronger final agent as a subsequent allocation contrast that holds the guide assignment fixed.[^krier][^organizing]
17. **Compare coordination against a credible centralized baseline.** Run matched cases through the modular workflow and a single-service or equal-budget multipass workflow with comparable source access. Specify the resource budget and report the quality and cost of each. CooperBench provides an empirical example of coordination costs in coding, a reason to allow either architecture to win in our study.[^krier][^cooperbench]
18. **Measure the value of a verifier.** Cross correct and flawed notes with the proposed verification step and a matched control. Define catches, false blocks, recovery, and cost. Keep the outcome grader independent of the verifier's decisions. Compare same-model and different-model verification only if the sample and budget support a model-diversity claim.[^krier][^runner]
19. **Evaluate a guide-selection policy after fixed assignments.** Prespecify which case requirements each proposed guide should address. Try a simple policy that selects guides from those requirements. Compare it with the best fixed assignment selected in development on new families. Include any routing calls and decision latency in the cost.[^krier][^organizing]

## Call budget on the two triage variants

| Design | Trajectories per repeat | Candidate calls per repeat |
| --- | ---: | ---: |
| Stage assignment or joint display order | 4 | 12 |
| Single placement | 10 | 30 |
| Pair gain or interaction | 14 | 42 |
| Pair versus same-card repeats or staged versus joint | 8 | 24 |
| Full focal plan | 22 | 66 |

The optional final-answer judge adds one call per completed trajectory. Final-only replay of all four eligible stage-assignment contexts uses two calls per context, one for each standardized note. The combined plan uses up to 20 candidate calls per repeat. Handoff coding uses the original received notes. Version any required structured note or new workflow role and apply it to every arm in its comparison.[^snapshot]

[^krier]: [Intelligence as a Resource, arXiv v1](https://arxiv.org/html/2612.04545v1).
[^cooperbench]: [CooperBench](https://arxiv.org/abs/2601.13295).
[^organizing]: [Organizing Intelligence](https://arxiv.org/abs/2611.05417).
[^cognitive]: [Measuring Progress Toward AGI: A Cognitive Framework](https://arxiv.org/abs/2605.28405).
[^runner]: [Workflow runner used in the scripted probes](https://github.com/jeronimodeleon/thinking-framework-benchmark/blob/1647e2faa60effd099fead2763b0ba0d8cb8e571/workflow_eval.py).
[^cases]: [Workflow cases and reference outcomes](https://github.com/jeronimodeleon/thinking-framework-benchmark/blob/1647e2faa60effd099fead2763b0ba0d8cb8e571/data/workflow_cases.json).
[^snapshot]: [Runner snapshot](runner-snapshot.json).

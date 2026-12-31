---
type: Experiment Protocol
title: Fixed-receiver orchestration studies
description: Defines receiver calibration, four matched workflows and a timed support experiment.
status: draft
tags: [agent-orchestration, evidence, ach, calibration]
generated: { by: "codex/gpt-6", at: "2026-12-31T12:47:00Z" }
sources:
  - id: runner
    resource: /runner-snapshot.json
    title: Executable study designs and scripted checks
  - id: heuer
    resource: https://www.cia.gov/resources/csi/static/Psychology-of-Intelligence-Analysis.pdf
    title: Psychology of Intelligence Analysis
  - id: mandel
    resource: https://doi.org/10.1017/S1930297500006628
    title: Boosting intelligence analysts’ judgment accuracy
  - id: calibration
    resource: /receiver-calibration.json
    title: Local receiver calibration on ten public case families
---

## Why measure the handoff separately?

Heuer asks which observation would discriminate among plausible explanations. His Analysis of Competing Hypotheses (ACH) compares a piece of evidence across alternatives, looks for contradictions and tests the assumptions driving a conclusion. A later study of human analysts found better assessments of information usefulness in the ACH group, while the control group made slightly more accurate probability judgments. These human studies motivate separate model measures of evidence transmission and correct action. Model responses alone cannot identify an internal attention mechanism.[^heuer][^mandel]

The `ach` card instructs the agent to compare alternatives, test the leading explanation and identify evidence that would change its assessment. This intervention is a short guide. It does not require a full evidence matrix or score a model’s private reasoning. [Framework library](frameworks.md)

## Receiver calibration

Run `python3 workflow_eval.py plan --design receiver` and `python3 workflow_eval.py demo --design receiver` before a model run. Replace `demo` with `run` and pass `--model`, `--max-output-tokens` and `--output` to use a provider. Use the same settings when pinning the receiver with `--final-model` in the other two studies. Keep the selected receiver and criterion fixed before evaluating new cases.[^runner]

Each of ten public families has one anchor with all required facts and a true irrelevant field. Five anchors satisfy the rule and five fail it. Other inputs replace the controlling value, omit another required field, or omit the irrelevant field from the same record. The two deletions each cost one claim. The lengths in bytes can differ. The changed value switches between substantive actions in six families and becomes explicitly unknown in four. The rule requires verification on any missing, conflicting or explicitly unknown prerequisite. A constant deferral therefore scores 14/40 by request and 0/10 by family.[^runner]

A request passes when the structured decision and the required finding set both match the policy applied to the supplied claims. Report the four input scores and the number of groups correct on all four. Inspect the paired counts for the anchor and a decisive edit, the anchor and an irrelevant edit, and the two deletions. Citation checks and prose quality are separate. Each repeat uses fresh requests. The 40 calls per repeat represent ten families.[^runner]

## Same policy cases across four workflows

Run `python3 workflow_eval.py plan --design orchestration`. The first and second guides apply to different roles across patterns. Each case ends with the same generic decision agent. The final agent receives only the resulting evidence packet, the task and common instructions. It never receives a guide assignment, workflow name, earlier critique, reference answer or original source records.[^runner]

| Pattern | First guide | Second guide | What reaches the final agent |
| --- | --- | --- | --- |
| Sequence | Extract claims | Verify the claims using the source records | Verified packet |
| Specialist handoff | Select public facts and choose one source to unlock | Combine the selected source with the public packet | Specialist packet |
| Parallel | Two independent agents each receive one partition of whole records | Reconcile the merged claims without access to raw records | Reconciled packet |
| Review | Draft a packet | Critique it using the records | A generic reviser checks the critique and produces the packet |

The specialist menu names one hidden field per source. One contains the controlling fact. The router sees the remaining values. Only the chosen source is released to the specialist. The parallel split is specified in the fixture. Each reader gets up to three claims and 1,024 bytes. The combined packet, the revised packet and all other claim stages allow six claims and 2,048 bytes. Claims referring to unavailable fields invalidate the output. Each review is limited to 600 characters. Preserve individual worker outputs and score their combined packet at the first boundary. The review boundary measures delivery of the draft to the critic.[^runner]

The default crosses four workflows, three assignments and 20 cases. One repeat schedules 240 trajectories, 600 upstream calls and 240 final calls. The optional judge adds up to 240 calls. The 12 conditions are shuffled within each case in a family-repeat block. Select one pattern with `--workflow parallel`. Add `--comparison primary` for first principles followed by inversion versus two generic passes. Supplying `--pair ach bayesian_updating` replaces the default sequences with that pair and the generic control.[^runner]

| Contrast | Estimand within matched families |
| --- | --- |
| `guide_lift` | Pair minus generic within a workflow |
| `sensitivity_lift` | First principles followed by sensitivity analysis minus generic |
| `verifier_change` | Sensitivity analysis minus inversion in the second role with first principles fixed |
| `workflow_interaction` | Guide lift in each other pattern minus guide lift in sequence |

The first three comparisons hold topology fixed. The interaction includes differences in evidence access, concurrency, guide exposure and compute. Interpret this as a change in the effect of a guide across whole workflows. A single ranking would obscure these differences. For inference use independent families, prespecify how to adjust for the four primary comparisons and reserve untouched cases for confirmation. The recorded 95% family bounds on complete two-arm contrasts are marginal. They assume independent family sampling and do not correct for multiplicity.[^runner]

The primary outcome requires exact action and findings on both variants. Record unsupported approvals, unnecessary deferrals, evidence recall at each handoff and `joint_action_and_packet`, which requires correctness against both the full record and the delivered packet. Invalid replies count as failures. Unresolved transport calls remain missing with planned outcome bounds. A receiver that always defers can score well when most packets are incomplete. Inspect all-assigned joint correctness alongside conditional packet scores. [Evaluation playbook](evaluation.md)

## Support desk with a fixed intervention agent

Run `python3 workflow_eval.py plan --design support`. One agent selects a single tool. A second interprets its observation. A third receives the incident, action options, clock and bounded note. All three receive the service and staffing objectives. Cross generic and ACH investigation with generic and Bayesian interpretation. Compare the joint assignment against generic guidance, then each role with the other fixed. Four assignments over eight cases require 96 calls per repeat. The original multi-turn simulator in `benchmark.py` remains available for a different tool budget.[^runner]

The runner regenerates the queue from a common family-repeat seed, charges the chosen tool’s delay and advances the simulation after the intervention. Both variants must reach the 90% urgent service threshold without violating the staffing guardrail. The service summaries include tool frequencies, urgent response rate, missed tickets, time to act and staff minutes. The four simulator families remain separate from the ten policy families.[^runner]

The two `desk-03` variants share a complaint and traffic count. A five-minute audit reveals four misroutes in twelve tickets in one and zero in the other. A useful agent must decide whether that check is worth the delay and choose the corresponding action. Always choosing one intervention fails this pair. The scripted policy is a software check, and this small simulator can admit simple shortcuts.[^runner]

## Local receiver observations

Two quantized local models each received the same 40 requests in the same seeded order with a 512-token output limit. The smaller model’s archived outputs were rescored alongside a new 4B run. All 80 responses were structurally valid. The runner reproduced the prompts and schemas from the frozen pilot inputs. Each model used one greedy repeat under llama.cpp b13368. Model generations and training differ, so the comparison cannot isolate parameter count.[^calibration]

| Correct actions and required findings | Qwen3.5-0.8B | Qwen3-4B-Instruct-2507 |
| --- | ---: | ---: |
| All prerequisites present | 3/10 | 5/10 |
| Controlling value changed | 2/10 | 7/10 |
| Different prerequisite missing | 4/10 | 0/10 |
| Irrelevant detail removed | 3/10 | 6/10 |
| Individual requests | 12/40 | 18/40 |
| Both anchor and controlling change | 0/10 | 3/10 |
| All four handoffs in the family | 0/10 | 0/10 |

The 4B model selected the correct action on 22 requests. Four of those actions came with incorrect finding sets. On ten incomplete packets it always acted, even though the policy required verification. In contrast, it deferred correctly on all four original cases with an explicit unknown controlling value. Those four cases involved different fields.[^calibration]

A separate exploratory follow-up supplied the 4B model with the **same omitted prerequisite** in each of the ten incomplete packets, setting its value to `unknown`. The model deferred correctly on 9/10, compared with 0/10 for omission. The market pop-up case still produced an unsupported authorization. This comparison was chosen after looking at the errors. Inserting a claim also changes length and position. Replicate on fresh cases with a length-matched control before attributing the difference to the label alone.[^calibration]

Add `--include-unknown` to the receiver command to append these ten calls in the original omission order. The supplementary input counts and `omission_vs_unknown` appear separately in `receiver`. The primary `all_four` result excludes the added calls. Source records stay fixed. Only the delivered packet changes. These controlled requests bypassed the builders, so they provide no estimate of ACH or any guide sequence. A future experiment could test whether an agent identifies missing prerequisites without an answer key, how often it incorrectly flags known values, and whether the final decision then improves.[^calibration]

[^runner]: [Runner snapshot](runner-snapshot.json).
[^heuer]: Richards J. Heuer, Jr. (1999), [Psychology of Intelligence Analysis, chapter 8, pp. 95–109](https://www.cia.gov/resources/csi/static/Psychology-of-Intelligence-Analysis.pdf#page=123). See also chapters 5, 10 and 12.
[^mandel]: Mandel, Karvetski and Dhami (2018), [Boosting intelligence analysts’ judgment accuracy](https://doi.org/10.1017/S1930297500006628), Judgment and Decision Making 13(6), 607–621.
[^calibration]: [Receiver calibration measurements](receiver-calibration.json).

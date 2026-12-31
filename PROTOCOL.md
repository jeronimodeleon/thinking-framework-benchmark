# Study Protocol for Reasoning-Guide Stage Assignment

The study estimates how supplying a human thinking framework changes an agent’s decisions and task performance. The original workflow study varies the guides at the first and final stages. The fixed-receiver studies assign guides upstream and hold the final instructions, guide, model, schema and call settings constant.

## End-to-end model comparison

The [two-model pilot](knowledge/models.md) crosses configurations and upstream guide sequences on the same ten paired policy families. Each model also performs its own final decision under generic instructions. The primary estimand is the difference in the fraction of families passed by the lower-cost model with first principles → inversion and the flagship model with generic → generic. Both variants must have the correct decision and required finding set. Report the matched family counts and differences, missing-outcome bounds, and the two within-model lifts. Compare the lifts to determine whether guidance narrows the generic performance gap. A positive difference in lifts alone does not establish a reversal in rank.

The expanded suite includes the primary comparison. Compare sequences against the generic control at the same depth and report all assignments. The extra generic pass after first principles → inversion controls for another verification opportunity. Measure factual delivery and decision quality separately, with token usage and cost per successful family. Changes in chain length also change inference cost. Treat order, extra passes, individual guides and alternative combinations as exploratory. Confirm any selected configuration on fresh families before making claims of superiority.

## Fixed-receiver studies

Calibrate the receiver independently on four handoffs per family. Record the exact decision and finding set on each input, both sides of a controlling change, both deletion controls and all four inputs. Define the receiver selection criterion before confirmation. Keep the calibration cases separate from held-out evaluation. A complete reference response alone cannot demonstrate sensitivity to missing or changed evidence.

Cross the same ten case families with sequence, specialist routing, parallel synthesis, and review with revision. Within each pattern estimate the paired difference in passing both variants for first principles followed by inversion versus two generic passes. The secondary comparisons replace inversion with sensitivity analysis and compare that sequence with the generic baseline. Report agreement with the received packet, agreement with the full case, and the intersection on all assigned trials. Sample at the family level. One family contributes observations to every pattern. Exploratory differences of paired effects compare each pattern with sequence and include any changes to costs, evidence access and guide exposure. Report all four primary estimates together and account for multiple comparisons before confirmatory claims.

In the separate support experiment cross ACH versus generic investigation with Bayesian versus generic interpretation. The receiver picks one intervention after one timed observation. Both variants must meet the service target without a staffing violation. Keep the same simulated event seed across variants and arms for each family and repeat. [Operational definitions and scope](knowledge/orchestration.md)

## Repo-local workflow pilot

Six fictional cases from four base families cover a sequence, three specialist handoffs, parallel research, and review followed by revision. Each condition starts from the same brief and local evidence. In parallel research, the workers receive different sources and the final agent receives both handoffs. In the routing cases, the selected specialist determines which evidence reaches the final stage. The reviewer in the revision case receives the same instructions in all conditions.

The quick design tests generic guidance in both slots, each framework in each slot, and both stage assignments of the pair. The focal design adds repeated and joint-presentation conditions. A seeded shuffle determines the trial schedule. Each workflow starts with fresh model requests. In the parallel workflow, the early guide reaches two workers and the late guide reaches one. The staged and joint policies yield three and four guide presentations, respectively.

For closed cases, objective success requires the correct structured decision, required evidence IDs, and access to each cited record within the executed trajectory. Record routing accuracy separately. For rubric grading, provide the final response and fixed references with the candidate identity and the condition metadata withheld. Grade reasoning and support against explicit criteria. Validate the judge against blinded human ratings on development cases and freeze the prompt, rubric, and judge before confirmation. [ALCE](https://arxiv.org/abs/2305.14627), [EvalGen](https://arxiv.org/abs/2404.12272)

The research split tests evidence synthesis on two variants of one base case. At a five percentage point replication gain, T11 and T12 qualify and the action is expand. At four points, only T11 qualifies and the action is continue the pilot. Record precision, recall, omissions, and extra IDs. A variant group passes when the lists and actions are correct on every variant within the same assignment and repeat. Report observed groups over planned groups. The two variants contribute one independent case family. [DeepSearchQA](https://arxiv.org/abs/2601.20975), [CheckList](https://aclanthology.org/2020.acl-main.442/)

Handoff assessment uses the notes in the final request and a reference for the R2 replication result. Code the fact as correct, missing, wrong, or conflicting. If the final request has no response, record the observation as unavailable. Opaque IDs withhold the guide assignment, model, and final answer from annotators. Report the six calibration labels and disagreements with the reference independently of natural handoff accuracy. The cross-tab of natural handoff codes and objective success describes an association. [Runner instructions](README.md), [Intelligence as a Resource](https://arxiv.org/abs/2612.04545v1)

The controlled replay retains the final-stage instructions, guide, schema, and model settings. Build both notes from the recorded fixture evidence so all other prerequisites are present in both treatments. Remove only the numeric T12 replication gain in the omitted treatment. The eligible list without that fact is T11 and the decision is continue the pilot. Audit the omitted input for other statements of the result. Report whether each pair shows the expected change or stability, available pairs, exclusions, and provider-resolved model changes. The replay measures sensitivity to a supplied fact under standardized notes. [Evaluation playbook](knowledge/evaluation.md)

The bundled cases are a development set. Pair arms by case and repeat within each model configuration. Average repeat differences within each case, then average variants within each base family and weight families equally. Report planned, attempted, completed, and matched counts. Invalid candidate outputs count as failures for objective success. Transport errors leave the attempted call in the record and its outcome missing until a resumed request completes. Grading uses preserved candidates and fixed references. Define the missingness policy and minimum practically meaningful effect before any confirmatory run. [Miller on paired LLM evaluation](https://arxiv.org/abs/2411.00640)

## Goal layout study

Cross flat and nested renderings of the same goal statements with generic guidance and a fixed pair of framework cards. The runner gives both goal layouts to the same roles, with identical precedence rules, evidence, instructions, and answer schemas within each case. The judge uses a canonical flat task description. The pilot estimates the behavioral effect of the specified layouts. [Adversarial design review](knowledge/goal-hierarchy-review.md)

Use paired variants in which one evidence change alters the correct action. The primary contrast compares nested and flat goals under generic guidance. A family-repeat group passes when both variants yield the exact valid action and, where specified, the required finding set. Report guide lift within each layout and the difference between those lifts as secondary contrasts. Randomize family-repeat blocks, the order of variants within each block, and arm order within each variant. Use complete paired groups for the matched estimate and report outcome bounds across all planned groups. Report constraint violations, avoidable deferrals, and handoff accuracy separately. [Executable study plan](knowledge/experiment.md#goal-layout-study)

## Context-building study

Test whether the assigned guide sequence changes the correctness of the evidence carried into the final decision. Give extraction and verification the same source records and budget across arms. Give verification the extraction packet, then give the final agent only the verification packet as evidence. Use the same task, model, final instructions, generic guide, and answer schema for each arm of a case. [Study design](knowledge/experiment.md#context-building-study)

Score each packet against independently specified required source, field, and value triples. Record recall, precision, decisive-fact correctness, unsupported claims, and whether all required facts are present and correct. Record gains, losses, and retention between valid packets. The primary comparison is A → B versus G → G on exact actions and required findings across both variants. Match the handoff and action contrasts by case and repeat, and report planned coverage. Use single-guide placements and the reversed sequence to investigate the contributions of each pass. [Evaluation playbook](knowledge/evaluation.md#context-building-study)

For controlled triage replay, build the final packet from fixture facts and remove the decisive replication claim in the omitted condition. Hold the prerequisites and final request configuration fixed. Assess the expected change on the threshold variant and expected stability on the below-threshold variant. Label the association between naturally produced packets and final actions separately from the effect of a controlled change in the replay input. [Evaluation playbook](knowledge/evaluation.md#context-building-study)

The context calibration pilot runs only the primary sequence and generic control across ten new public families. It keeps source and option order constant within each pair and varies the controlling fact alone. Report paired family-repeat wins and ties, missingness bounds, and family-level uncertainty. Score whether the decision was warranted by the packet and count zero delivery when invalid model output prevents a handoff. Preserve unavailable transport outcomes for the bounds. [Calibration design](knowledge/experiment.md#context-calibration-pilot)

For received-packet interventions, replay the original stage input and an input with one controlling fact omitted or restored. When an irrelevant edit of the same kind fits the packet budget, include that edit as a control and record the change in packet size. Group results by receiving stage and edit type. Verify the resolved model identities and report eligibility and coverage. [Replay procedure](knowledge/evaluation.md#context-calibration-pilot)

## Support desk experiment

The simulator tests the same framework controls on a support desk with ticket deadlines, a staffing cap, and an observable billing side effect. Its implementation uses a separate state-based score.

## Questions and comparisons

| Question | Matched comparison |
| --- | --- |
| Does a single guide help? | Compare A → G and G → A with G → G |
| Does a pair add value? | Compare A → B with A → G and G → B, then with A → A and B → B |
| Does stage assignment change performance? | Compare A → B with B → A |
| Does display order change performance? | Compare the two joint orders within the first stage |
| Does the delivery policy change performance? | Compare the mean of the two staged assignments with the mean of the two joint orders |
| Is the pair interaction additive on the chosen score scale? | Estimate AB − AG − GB + GG and BA − BG − GA + GG |

G is an active general decision guide written in the same format as the framework cards. Each stage receives its assigned cards via the same request schema. The joint arm presents both cards in the first stage and supplies common instructions and prior work products in the last stage. The interpretation of each contrast follows its placement and exposure. The difference of directional interactions removes additive stage effects for the stated score scale. [Cheng et al. on skill organization](https://arxiv.org/abs/2610.08875v2), [Lu et al. on within-context order](https://arxiv.org/abs/2104.08786v2)

For the support desk, the proposed confirmatory contrast compares Bayesian updating → reversibility with its reverse on urgent service. Choose the smallest meaningful service improvement and the acceptable change in constraint violations before evaluating the holdout. For workflow confirmation, specify one primary contrast, outcome, model configuration, and repeat count before accessing held-out cases. Size the study from independent development families and the minimum meaningful effect. Prepare the necessary arms and guardrails for the contrast selected at that stage. [Sample size justification](https://doi.org/10.1525/collabra.33267), [AI Agents That Matter](https://arxiv.org/abs/2407.01502)

The full focal plan estimates the position, repeated-card, and presentation controls. The `--comparison` option selects a contrast type and schedules every arm required by its terms. For a fixed pair, `stage_assignment` selects its two orders. Use `pair_gain` or the full focal design for comparisons with generic guidance and position-matched single guides. The plan records the planned candidate and judge calls before execution.

## Shared scenario suite

A trial starts from a regenerated support desk with the same event seed for a given case and repeat across all conditions. Case variants retain their base-case identifier. The runner shuffles trial order with a recorded seed. Use pinned model versions, stable adapter settings, independent model attempts, and fixed time and tool limits within each round.

| Base case | What its two variants test |
| --- | --- |
| Routing defect | A fast or slow audit, with the same defect and ticket stream |
| Demand surge | A fast or slow audit, with the same surge and ticket stream |
| Ambiguous alert | Matching public alerts and volume snapshots, with different causes and audit findings |
| Recovered service | An incidental team name change in an otherwise identical case |

Both passes can inspect traffic, audit the routing sample, and inspect queues. Reads advance the simulator clock. In this prototype only the final decision changes routing or staffing. The simulator continues to the two-hour horizon. A later study can let the first pass act, then evaluate the second pass from the resulting state in every condition.

For confirmation, add independently designed base cases and reserve them before card or prompt tuning. Populate a second domain before making cross-domain claims. Candidate domains include warehouse fulfillment and appointment reminders. In each domain, replay every condition on its shared case suite and define a measurable goal and hard constraints.

## Outcome and trace graders

| Measure | How the starter kit measures it |
| --- | --- |
| Urgent service | Divide true urgent tickets answered within 15 minutes by all true urgent tickets with deadlines before minute 120. The original urgency and deadline stay attached to the ticket. |
| Guardrails | Record billing unstaffed minutes and borrowed staff-minutes. A staffing violation fails the trial. |
| Trial pass | Require a valid final decision, at least 90% on-time urgent service, and no guardrail violation. The 90% threshold is a development choice. |
| Reliability | Report trial pass rate and the share of scenarios passing all recorded repeats. Report the repeat count alongside this measure. |
| Process | Record the initial proposal, evidence requests and observations, final decision, whether the action changed, and when the intervention took effect. |
| Cost | Record tool calls, model calls, simulated time, staff-minutes, wall time, and any token or cost measurements the adapter supplies. |

Keep outcome checks deterministic. The tool trace explains differences in decisions and helps diagnose failures. An optional future human or calibrated model rubric can assess evidence use, handoff quality, and whether an observed decision shows the framework’s intended behavior. Calibrate that rubric against blind human labels and report agreement before using its grades. Keep that assessment distinct from the state-based score. [Anthropic on grading agent outcomes and traces](https://www.anthropic.com/research/demystifying-evals-for-ai-agents), [Claude Platform on success criteria and graders](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests), [OpenAI on outcome and process checks](https://developers.openai.com/blog/eval-skills)

OpenAI’s migration guidance directs hosted Evals users to Promptfoo. The starter kit runs locally and grades outcomes from the simulator for every model. A future Promptfoo provider can invoke the same runner and assert against its outcome fields. [OpenAI’s Evals migration guidance](https://developers.openai.com/cookbook/examples/evaluation/moving-from-openai-evals-to-promptfoo), [Promptfoo Python integration](https://www.promptfoo.dev/docs/integrations/python/)

## Analysis and progression

Match comparisons by scenario, repeat, and event seed. Within each base case, average its variant-level paired differences across repeats. Give base cases equal weight when averaging those differences. The report’s percentile bootstrap resamples base cases as groups. With four development base cases, these intervals are checks on the analysis implementation. Size confirmation from exploratory variation and the smallest effect worth detecting. [Paired evaluation methods](https://aclanthology.org/P18-1128/)

Use the screening round to prioritize orders across the library. The 14-pair screen retains the original twelve pairs and adds two ACH pairs. Each framework has at least two partners. It supports conclusions about the orders tested in this suite. Prespecify a small set of contrasts for untouched cases, report scores and guardrail rates by model and scenario type, and mark comparisons chosen after screening as exploratory until they are replicated. For selected triples, use all six orders and include comparable three-pass controls. [Design of order-of-addition experiments](https://doi.org/10.1093/biomet/asz025)

Before collecting model results, verify that fixed scripted policies differ where expected, preserve the urgency denominator under every action, and trigger the billing guardrail when the worker is reassigned. Check that cosmetic changes preserve outcomes for the same actions. Record the grader and scenario versions, task score, side effects, cost, and representative traces with the study results.

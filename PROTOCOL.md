# Draft Study Protocol for Thinking Frameworks in Tool Using Agents

The study estimates how supplying a human thinking framework changes an agent’s decisions and task performance. The repo-local pilot holds each case and workflow fixed and varies the guides assigned to the first and final stages.

## Repo-local workflow pilot

Five fictional cases cover a sequence, two specialist handoff cases, parallel research, and review followed by revision. For each case, every framework condition starts from the same brief and local evidence. Workers in the parallel case receive different sources and the final agent receives both handoffs. The routing agent chooses one specialist and that choice determines which evidence the final agent receives. The reviewer in the revision case uses the same instructions in all conditions.

The quick design tests generic guidance in both slots, each framework in either slot, and the pair in both orders. The focal design adds repeated and joint-presentation controls. The runner uses a common seeded schedule, with independent model requests for each run. The demo uses scripted participants to check execution.

Score the task with clearly stated case criteria. If a judge is enabled, give it the reference evidence, final answer, and rubric. Withhold the candidate model, assigned guides, and process trace. Code checks specialist routing against the fixture. Report judged coverage, completed trials, mean rubric scores, and paired differences for matching case and repeat. Inspect cases where styles or citations may hint at a treatment and calibrate the judge against human ratings before treating a score difference as a confirmed result. [Anthropic agent evals](https://www.anthropic.com/research/demystifying-evals-for-ai-agents), [OpenAI agent skill evals](https://developers.openai.com/blog/eval-skills)

The bundled cases are a development set. Freeze the guides and rubric before a held-out run. Select matched contrasts and a minimum practical effect in advance. Report case-level outcome differences alongside the route and handoff traces so a change in answer quality can be tied to observed decisions.

## Support desk experiment

The simulator tests the same framework controls on a support desk with ticket deadlines, a staffing cap, and an observable billing side effect. Its implementation uses a separate state-based score.

## Questions and comparisons

| Question | Matched comparison |
| --- | --- |
| Does a single guide help? | Compare A → G and G → A with G → G |
| Does a pair add value? | Compare A → B with A → G and G → B, then with A → A and B → B |
| Does the order change performance? | Compare A → B with B → A |
| Does presenting both guides up front change performance? | Compare the ordered passes with both cards supplied in the first pass, averaging the two display orders within each case |

G is a general decision guide written in the same format as the framework cards. Each pass gets its assigned card or cards via the same request schema. The joint arm presents both cards in pass one and supplies the common instructions and prior decision record in pass two. The same handoff fields, read allowance, simulator, and scoring apply across arms.

Treat Bayesian updating → reversibility minus its reverse as the first proposed confirmatory contrast. The secondary contrasts examine the contribution of each position, repetition, and joint presentation. Choose the smallest meaningful improvement in urgent service and the acceptable change in constraint violations before evaluating the holdout. The direction and size of any improvement are empirical questions.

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

Use the screening round to prioritize orders across the library. The bundled 12-pair design gives every framework two partners. It supports conclusions about the orders tested in this suite. Prespecify a small set of contrasts for untouched cases, report scores and guardrail rates by model and scenario type, and mark comparisons chosen after screening as exploratory until they are replicated. For selected triples, use all six orders and include comparable three-pass controls. [Design of order-of-addition experiments](https://doi.org/10.1093/biomet/asz025)

Before collecting model results, verify that fixed scripted policies differ where expected, preserve the urgency denominator under every action, and trigger the billing guardrail when the worker is reassigned. Check that cosmetic changes preserve outcomes for the same actions. Record the grader and scenario versions, task score, side effects, cost, and representative traces with the study results.

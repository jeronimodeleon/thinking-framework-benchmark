---
type: Methodology Review
title: Benchmark methodology audit
description: Compares the runnable benchmark with published evaluation methods and defines the checks for a live study.
status: draft
tags: [benchmark, research-methods, judge-calibration, reproducibility]
generated: { by: "codex/gpt-6", at: "2026-12-02T06:46:38Z" }
sources:
  - id: runner
    resource: Local review of workflow_eval.py model_api.py and data/workflow_cases.json and scripted checks on 2026-12-02
    title: Workflow runner implementation and offline audit
  - id: runner-snapshot
    resource: /runner-snapshot.json
    title: Recorded workflow and support desk verification
  - id: anthropic
    resource: https://www.anthropic.com/research/demystifying-evals-for-ai-agents
    title: Demystifying evals for AI agents
  - id: openai
    resource: https://developers.openai.com/api/docs/guides/evaluation-best-practices
    title: Evaluation best practices
  - id: skill-evals
    resource: https://developers.openai.com/blog/eval-skills
    title: Testing Agent Skills Systematically with Evals
  - id: skillsbench
    resource: https://arxiv.org/html/2602.12670
    title: SkillsBench
  - id: agents-that-matter
    resource: https://arxiv.org/abs/2407.01502
    title: AI Agents That Matter
  - id: checklist
    resource: https://aclanthology.org/2020.acl-main.442/
    title: Beyond Accuracy Behavioral Testing of NLP Models with CheckList
  - id: tau-bench
    resource: https://arxiv.org/abs/2406.12045
    title: Tau-bench
  - id: evalgen
    resource: https://arxiv.org/abs/2404.12272
    title: Who Validates the Validators
  - id: mt-bench
    resource: https://arxiv.org/abs/2306.05685
    title: Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena
  - id: paired-eval
    resource: https://aclanthology.org/P18-1128/
    title: The Hitchhiker’s Guide to Testing Statistical Significance in NLP
  - id: sample-size
    resource: https://doi.org/10.1525/collabra.33267
    title: Sample Size Justification
  - id: prereg
    resource: https://www.cos.io/initiatives/prereg
    title: Preregistration guidance
---

The current harness supports a controlled development pilot. It runs the same case under every assigned guide condition and records decisions made across distinct model calls. The five workflow cases share four base situations if the two supplier variants are treated as one family. The support desk has four base families of its own. Both suites can test the harness. A comparative study needs independently authored held-out cases and evidence that its graders measure the intended outcomes.[^runner][^runner-snapshot][^agents-that-matter]

## Verified in the runnable benchmark

| Practice | What the offline audit found |
| --- | --- |
| Matched cases and calls | Quick, focal, and screen executed 35, 55, and 245 scripted trajectories with 84, 132, and 588 candidate calls. Every case received every planned condition. With scripted replies fixed, the bookstore prompts matched across focal conditions after the assigned guides were removed. |
| Active control and ordering | Focal includes all nine combinations of generic guidance and the two cards in the early and final positions, plus both display orders of the cards up front. The order contrast tests which framework goes in which stage of this workflow. |
| Task outcome and process | The support desk scores final service and staffing state in code. The workflow runner records routes, stage outputs, and evidence IDs. Its only deterministic business criterion is the specialist choice. Other workflow criteria use an optional rubric judge. |
| Blinded grading inputs | The workflow judge receives the task, case evidence, rubric, and one final answer. Condition, model identity, and traces are absent from the request. The answer can still reveal clues about the candidate or treatment. |
| Reproducible plans | The workflow JSON records the shuffled trial plan and data hashes. The seed controls the run order. The client uses provider generation defaults and a 1,200-token output limit. |

Matched guidance comparisons appear in SkillsBench. Anthropic and OpenAI recommend grading the outcome and using traces to check how it was reached. The support desk's state-based checks and all-repeat success measure follow the approach used by τ-bench.[^runner][^runner-snapshot][^skillsbench][^anthropic][^skill-evals][^tau-bench]

## Changes to make before relying on live scores

1. **Test the graders with known answers.** The demo's scripted judge returns false for every criterion. It verifies that grading runs and returns the expected shape. For each case, write a passing reference, a plausible answer that fails a decisive requirement, and an alternative valid solution where applicable. Check that each rubric criterion follows from the task. For example, the investment case asks for a brief recommendation with evidence, while its rubric also expects an explanation that rules out both alternatives. Make that expectation explicit or narrow the rubric.[^runner][^anthropic][^openai]
2. **Give closed decisions and evidence access checks in code.** In a scripted wrong-route run for `supplier-certificate`, the candidate saw S1 and S3, yet its final answer could cite S2. The judge saw S2 and the runner recorded only a routing failure. Add structured decision and evidence ID fields for closed tasks. Check the decision against acceptable outcomes and require cited IDs to be present in the trajectory's observed evidence. Use the rubric to assess whether the cited evidence really supports the claim and to grade open-ended work such as a bookstore pilot. Add an approval variant to the supplier cases so an agent that always holds cannot pass the outcome check.[^runner][^anthropic][^skill-evals][^checklist]
3. **Calibrate the judge on development answers.** Have blinded reviewers label a small sample across workflows, answer quality, and the model configurations being compared. Have a second reviewer label a subset. Check per-criterion agreement and false positives and negatives, including confident wrong answers and equally correct answers of different lengths. Freeze the judge model, prompt, and rubric after calibration. Judge for usefulness, correctness, and groundedness. Use concrete behaviors such as a valid handoff or a change after new evidence to study framework use.[^openai][^evalgen][^mt-bench]
4. **Record failures and budgets.** The workflow CLI averages grades on available matched pairs and an API transport error can abort a batch before JSON is written. In the pilot, run small case batches across all their planned conditions. Before a larger run, persist completed trials, fingerprint the code, prompts, and data, and record the candidate and judge configurations, attempts, token caps and usage, timestamps, and latency. Prespecify a bounded retry rule for provider errors and how unresolved infrastructure or judge errors affect coverage. Count invalid candidate outputs as failures on the task success endpoint. Report attempted, completed, graded, and matched counts. Use the same candidate call and output budgets within each model comparison.[^runner][^agents-that-matter][^anthropic]

## Analyze and confirm

- **Pilot a focal pair.** Run one case first to check the live request and grader, then use one pinned model across the five development cases. The focal plan has 55 trajectories and 132 candidate calls per repeat, with up to 55 judge calls. Fix the repeat count before the batch. Expand to the screen and model tiers after reviewing coverage, grader agreement, and ceiling or floor effects. Keep the evidence, actions, and outcomes repo-local. See the [run commands](evaluation.md).[^runner-snapshot][^anthropic][^skillsbench]
- **State the contrast.** Use `A → B` minus `B → A` to measure the effect of stage assignment. Measure pair value against each matched single placement and against repeated single cards. The four-condition interaction `score(A → B) - score(A → G) - score(G → B) + score(G → G)` estimates gain beyond additive single-placement effects on the chosen score scale. Keep guide wording comparable in length and specificity, with methods that apply across cases. An effect applies to the tested card wording and workflow. For a broader claim about a framework, repeat a selected comparison with an independently written card that expresses the same method. See the [experiment design](experiment.md).[^runner][^skillsbench]
- **Pair the uncertainty analysis by case family.** Match conditions on case, model configuration, and repeat. Average repeat differences within each case and combine related variants within their base family. Give families equal weight unless the study specifies a target task mix. Report the effect size, independent family count, and an interval that resamples whole families when there are enough families to support it. The workflow CLI currently shows four descriptive contrasts for its configured comparison pair. Use the raw trials for the full screen, repeat, and joint-presentation contrasts. For tasks with a pass threshold, report the success rate and the fraction passing all `k` attempts at a stated `k` when reliability matters.[^runner][^paired-eval][^sample-size][^tau-bench]
- **Confirm once on fresh case families.** Reserve the holdout before tuning or choosing pairs. Keep variants together and add cases with different relevant facts, including examples where an expected route or decision flips and irrelevant names vary. Once the pilot is complete, record the selected pair, primary contrast and outcome, smallest worthwhile effect, sample size justification, fixed settings, and exclusion rules before opening the holdout. Report the broad screen as exploratory and account for multiplicity if making several confirmatory claims. Add new workflows and model configurations as the scope of the claim grows.[^agents-that-matter][^checklist][^sample-size][^prereg]

[^runner]: Audit of `workflow_eval.py`, `model_api.py`, and `data/workflow_cases.json` in the benchmark workspace on December 2, 2026.
[^runner-snapshot]: [Runner snapshot](runner-snapshot.json).
[^anthropic]: [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents).
[^openai]: [Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices).
[^skill-evals]: [Testing Agent Skills Systematically with Evals](https://developers.openai.com/blog/eval-skills).
[^skillsbench]: [SkillsBench](https://arxiv.org/html/2602.12670).
[^agents-that-matter]: [AI Agents That Matter](https://arxiv.org/abs/2407.01502).
[^checklist]: [CheckList](https://aclanthology.org/2020.acl-main.442/).
[^tau-bench]: [τ-bench](https://arxiv.org/abs/2406.12045).
[^evalgen]: [Who Validates the Validators?](https://arxiv.org/abs/2404.12272).
[^mt-bench]: [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685).
[^paired-eval]: [The Hitchhiker’s Guide to Testing Statistical Significance in NLP](https://aclanthology.org/P18-1128/).
[^sample-size]: [Sample Size Justification](https://doi.org/10.1525/collabra.33267).
[^prereg]: [Center for Open Science preregistration guidance](https://www.cos.io/initiatives/prereg).

---
type: Methodology Review
title: Benchmark methodology audit
description: Compares the runnable benchmark with published evaluation methods and defines the checks for a live study.
status: draft
tags: [benchmark, research-methods, judge-calibration, reproducibility]
generated: { by: "codex/gpt-6", at: "2026-12-05T17:58:24Z" }
sources:
  - id: runner
    resource: Benchmark project workflow_eval.py workflow_analysis.py model_api.py data/workflow_cases.json and test_workflow_eval.py
    title: Workflow implementation and verification tests
  - id: initial-audit
    resource: https://github.com/jeronimodeleon/thinking-framework-benchmark/tree/0dcb4bee5756dd8f823a6d65502b48844222a121
    title: Benchmark revision used for the independent reviews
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
    resource: https://arxiv.org/abs/2602.12670v4
    title: SkillsBench v4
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
  - id: paired-estimates
    resource: https://arxiv.org/abs/2411.00640
    title: Adding Error Bars to Eval
  - id: citation-quality
    resource: https://arxiv.org/abs/2305.14627
    title: Enabling Large Language Models to Generate Text with Citations
  - id: skill-utility
    resource: https://arxiv.org/html/2610.08875v2#S3.SS6
    title: An Empirical Study of Agent Skills' Downstream Utility
  - id: guide-wording
    resource: https://arxiv.org/abs/2310.11324v2
    title: Quantifying Language Models' Sensitivity to Spurious Features in Prompt Design
  - id: sample-size
    resource: https://doi.org/10.1525/collabra.33267
    title: Sample Size Justification
  - id: prereg
    resource: https://www.cos.io/initiatives/prereg
    title: Preregistration guidance
---

Four independent AI research reviews examined experimental design, measurement, reproducibility, and related work at revision `0dcb4be`. The protocol and runner revisions below address findings that could be verified with repo-local fixtures. The current development suite has six cases in four families. Five closed cases in three families support an objective endpoint. The separate support desk has four development families.[^initial-audit][^runner][^runner-snapshot]

## Findings and implementation

| Review | Evidence and disposition |
| --- | --- |
| Experimental design | The previous summary covered a single pair even in the twelve-pair screen. The workflow runner now derives contrasts from the complete condition matrix. It estimates both directional interactions and, for focal runs, distinguishes stage assignment, joint display order, and comparisons of delivery policies. It uses matched case and repeat values followed by case-family averaging. [^initial-audit][^runner][^paired-eval][^paired-estimates] |
| Measurement | A scripted wrong-route completion cited a certificate withheld from the executed trajectory. The previous runner recorded the routing error and accepted a full-credit injected rubric grade. Closed cases now check citation access, required IDs, and the structured decision in code. A certificate counterfactual tests approval as well as hold. [^initial-audit][^runner][^citation-quality][^checklist] |
| Reproducibility | In the previous runner a provider transport error could prevent completed attempts from being written. The current CLI saves the attempted trials and planned coverage on a provider or judge request error. It records source and input hashes, the schedule, model specifiers, request settings, and candidate and judge latency. [^initial-audit][^runner][^agents-that-matter] |
| Related work | Cheng et al. compare flat, ordered, staged, and dependency-based delivery of fixed procedural skill sets. SkillsBench compares procedural guidance on matched tasks. The paper frames this study as an estimate of exchanging fixed human reasoning guides between prescribed workflow stages, with scope limited to the tested cards and workflows. [^skill-utility][^skillsbench] |

## Measurement and interpretation

The deterministic workflow endpoint requires the accepted decision, required citation IDs, and access to every cited record somewhere in the observed trajectory. This measures provenance of declared citations and structured decisions. The rubric assesses evidential support and open-ended quality. The support desk measures final service, staffing constraints, and all-repeat success from simulator state.[^runner][^citation-quality][^anthropic][^skill-evals][^tau-bench]

The active control is generic decision guidance. Stage assignment swaps the guides between roles. Joint display order permutes the same text within a stage. Delivery policy also changes final-stage access and, in parallel work, the number of guide presentations. A robustness study can repeat a selected pair with independently written, meaning-preserving text. An empty-guide comparison would estimate the contribution of supplied guidance relative to the same unguided workflow.[^runner][^skill-utility][^guide-wording]

## Development and confirmation

- **Pilot one pair and one pinned model.** The focal plan has 66 trajectories and 154 candidate calls per repeat, with up to 66 judge calls. Use a single-case preflight to verify provider compatibility and test the rubric with a passing reference, a decisive near miss, and a valid alternative when applicable. Use the screen to select comparisons for confirmation. See the [run commands](evaluation.md).[^runner-snapshot][^anthropic][^skillsbench]
- **Calibrate the judge on development answers.** Sample responses across conditions, workflows, model configurations, and answer lengths. Use condition-blind human criterion labels and independent duplicate labels on a subset. Examine per-criterion confusion counts and judge-minus-human differences in paired effects. Freeze the judge, prompt, rubric, and procedures before confirmation.[^openai][^evalgen][^mt-bench]
- **Prespecify outcomes and failure handling.** The runner includes invalid candidate responses as objective failures. Report missing objective scores and rubric grades through each contrast's planned and matched counts. Before scaling, record effective model IDs, provider stop reasons, and candidate and judge usage where available. Prespecify the policy for transient provider errors and assess sensitivity to unresolved missing outcomes.[^runner][^agents-that-matter][^paired-estimates]
- **Confirm on fresh case families.** Reserve whole families before tuning. Fix the primary contrast, endpoint, model configuration, minimum worthwhile effect, and repeat count. Use independent family variation to justify the confirmation sample, and report matched effects with uncertainty estimated over families. The four development families provide descriptive pilot estimates. Account for multiplicity when making multiple confirmatory claims.[^agents-that-matter][^sample-size][^prereg][^paired-eval]

[^runner]: Workflow runner, estimator, fixtures, and regression tests.
[^initial-audit]: [Benchmark revision reviewed](https://github.com/jeronimodeleon/thinking-framework-benchmark/tree/0dcb4bee5756dd8f823a6d65502b48844222a121).
[^runner-snapshot]: [Runner snapshot](runner-snapshot.json).
[^anthropic]: [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents).
[^openai]: [Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices).
[^skill-evals]: [Testing Agent Skills Systematically with Evals](https://developers.openai.com/blog/eval-skills).
[^skillsbench]: [SkillsBench v4](https://arxiv.org/abs/2602.12670v4).
[^agents-that-matter]: [AI Agents That Matter](https://arxiv.org/abs/2407.01502).
[^checklist]: [CheckList](https://aclanthology.org/2020.acl-main.442/).
[^tau-bench]: [τ-bench](https://arxiv.org/abs/2406.12045).
[^evalgen]: [Who Validates the Validators?](https://arxiv.org/abs/2404.12272).
[^mt-bench]: [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685).
[^paired-eval]: [The Hitchhiker’s Guide to Testing Statistical Significance in NLP](https://aclanthology.org/P18-1128/).
[^paired-estimates]: [Adding Error Bars to Eval](https://arxiv.org/abs/2411.00640).
[^citation-quality]: [Enabling Large Language Models to Generate Text with Citations](https://arxiv.org/abs/2305.14627).
[^skill-utility]: [An Empirical Study of Agent Skills' Downstream Utility, v2](https://arxiv.org/html/2610.08875v2#S3.SS6).
[^guide-wording]: [Quantifying Language Models' Sensitivity to Spurious Features in Prompt Design](https://arxiv.org/abs/2310.11324v2).
[^sample-size]: [Sample Size Justification](https://doi.org/10.1525/collabra.33267).
[^prereg]: [Center for Open Science preregistration guidance](https://www.cos.io/initiatives/prereg).

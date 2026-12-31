# Stage Assignment of Reasoning Guides in Multi-Stage LLM Workflows

**Research question** On matched tasks, how does assigning the same two reasoning guides to different stages affect observable decisions and task outcomes?

## Abstract

Introduce the matched scenario design and framework assignment intervention. Describe the fixed model-call workflows, the stateful support desk, and their evaluation endpoints. Add effect estimates and uncertainty after confirmation.

## Introduction

Describe how the supplied guide can influence evidence acquisition, choice, and revision. Define the contribution as a controlled benchmark of fixed guide assignments, with stage-specific controls, case-specific outcome scoring, and decision traces.

## Related work

- Mental-model prompting. MeMo prompts the model to select mental models. SELF-DISCOVER selects, adapts, and composes reasoning modules at task level. A University of Stavanger thesis compares zero, one, and two mental models and a general reasoning prompt on written questions, with human grading on a subset. [Guan et al.](https://arxiv.org/abs/2402.18252v1), [Zhou et al.](https://arxiv.org/abs/2402.03620), [Kvalvaag and Nikolaichuk](https://uis.brage.unit.no/uis-xmlui/bitstream/handle/11250/3206855/no.uis%3Ainspera%3A317760201%3A120690869.pdf?isAllowed=y&sequence=1)
- Guidance organization. SkillsBench evaluates matched tasks with and without procedural skill packages. Cheng et al. hold those packages fixed and compare flat, sequential, staged, and dependency-based organization. SkillComposer jointly learns skill selection, count, and order. These studies motivate a controlled swap of a fixed pair of reasoning guides between workflow stages. [SkillsBench v4](https://arxiv.org/abs/2602.12670v4), [Cheng et al. v2](https://arxiv.org/html/2610.08875v2#S3.SS6), [SkillComposer v1](https://arxiv.org/abs/2606.32025v1)
- Stateful evaluation. Use the distinctions between end-state grading, intermediate milestones, and trial reliability to motivate the measurement design. [τ-bench](https://arxiv.org/abs/2406.12045), [ToolSandbox](https://aclanthology.org/2025.findings-naacl.65/)

## Benchmark and methods

Document the guide realizations, case families, model settings, and matched schedule. Define the difference between stage assignment, joint display order, and staged versus joint delivery. State each stage's guide exposure, including the two early recipients in parallel research. Define objective success, the auxiliary rubric, judge calibration, and simulator outcomes. Record the primary contrast and held-out analysis plan before running confirmation.

## Results

- Table of outcome scores, attempted and matched coverage, and correct route choices by workflow and condition.
- Plot of paired case-family effects for A → B versus B → A and each position-matched single.
- Table of both models under generic and guided passes, with the guided lower-cost model versus the generic flagship, each model’s lift and cost per successful family. Report [longer chains](knowledge/models.md) separately with equal-depth controls.
- Plot of outcome against number of calls and latency. Include staffing and urgent service measures for any simulator runs.
- Two trace examples showing the same starting case, the evidence observed in each order, and the resulting interventions. Include a case where the reverse or generic condition performs better if one appears in the evaluation.

## Discussion and limitations

Interpret the estimates at the level of the assigned text, workflow roles, and tested model configurations. Use requests, handoffs, and actions as evidence of observable behavior. Consider independently written guide variants before making claims about robustness to wording. [Prompt format sensitivity](https://arxiv.org/abs/2310.11324v2), [Faithfulness of model explanations](https://arxiv.org/abs/2305.04388v2)

## Reproducibility and writing workflow

Release the versioned cards and public cases, runner, graders, model settings, paired analysis, and figure source tables with the manuscript. Preserve held-out cases according to the study’s release plan. Prepare a study idea and results log for outlining, check related work against the published papers, draft sections from the logs, and generate plots from the exported data. The starter kit’s `report` command produces materials in the naming convention expected by PaperOrchestra. [PaperOrchestra](https://github.com/google-research/paper-orchestra)

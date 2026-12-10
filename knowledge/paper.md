---
type: Research Outline
title: Paper plan
description: Connects the study design, related research, and experimental artifacts to a manuscript outline.
status: draft
tags: [paper, related-work, paper-orchestra]
generated: { by: "codex/gpt-6", at: "2026-12-01T15:02:44Z" }
sources:
  - id: project-outline
    resource: Benchmark project PAPER_OUTLINE.md and raw_materials
    title: Working manuscript outline and writing inputs
  - id: stavanger-pairs
    resource: "https://uis.brage.unit.no/uis-xmlui/bitstream/handle/11250/3206855/no.uis%3Ainspera%3A317760201%3A120690869.pdf?isAllowed=y&sequence=1"
    title: Improving Decision-Making Abilities of Generative Large Language Models by Combining Multiple Points of View
  - id: memo
    resource: https://arxiv.org/abs/2402.18252v1
    title: Towards Generalist Prompting for Large Language Models by Mental Models
  - id: self-discover
    resource: https://proceedings.neurips.cc/paper_files/paper/2024/hash/e41efb03e20ca3c231940a3c6917ef6f-Abstract-Conference.html
    title: Self-Discover Large Language Models Self-Compose Reasoning Structures
  - id: skillsbench
    resource: https://arxiv.org/abs/2602.12670v4
    title: SkillsBench
  - id: skill-utility
    resource: https://arxiv.org/html/2610.08875v2#S3.SS6
    title: An Empirical Study of Agent Skills' Downstream Utility
  - id: skillcomposer
    resource: https://arxiv.org/abs/2606.32025v1
    title: Generative Skill Composition for LLM Agents
  - id: tool-sandbox
    resource: https://aclanthology.org/2025.findings-naacl.65/
    title: ToolSandbox
  - id: paper-orchestra
    resource: https://github.com/google-research/paper-orchestra/blob/main/paper_writing_cli.py
    title: PaperOrchestra raw materials interface
---

**Working title** Stage Assignment of Reasoning Guides in Multi-Stage LLM Workflows

The proposed contribution is a controlled test of assignments of a fixed pair of reasoning guides to stages of matched workflows. The design measures stage assignment, within-stage display order, and interactions on a prespecified outcome scale. Use decision traces to characterize observed behavior. See [experiment design](experiment.md) and [evaluation and reproducibility](evaluation.md).[^project-outline]

## Prior work to position against

- A University of Stavanger bachelor’s thesis compared written decision questions under zero, one, and two mental models and a general reasoning prompt. Human grading covered a subset of scenarios.[^stavanger-pairs]
- MeMo uses first principles and inversion as examples and lets the model select mental models. SELF-DISCOVER lets the model select, adapt, and compose a reasoning structure for a task. The proposed benchmark assigns the cards and their placements experimentally.[^memo][^self-discover]
- SkillsBench v4 evaluates matched no-Skill and curated-Skill tasks with deterministic verifiers. Cheng et al. compare flat, sequential, staged, and dependency-based organization of fixed procedural skill sets. SkillComposer jointly learns skill subset, count, and order. These precedents motivate estimating a narrower fixed-card assignment effect.[^skillsbench][^skill-utility][^skillcomposer]
- ToolSandbox evaluates intermediate milestones and final state across valid trajectories. The support desk applies state-based scoring to simulated service and staffing outcomes.[^tool-sandbox]

See [research agent methods](research-agents.md) for precedents on research tasks, experiment loops, and result reproduction.
The [intelligence as a resource review](intelligence-as-a-resource.md) relates work on coordinated AI services to the benchmark's guide assignments and handoffs.

## Manuscript structure

1. **Introduction** Define guide assignment, joint display order, and the application scope.
2. **Methods** Describe the fixed workflows, guide exposures, case families, model and judge versions, grading validation, and primary endpoint. State the holdout and failure policy.
3. **Results** Report generic baselines, family-level effects, coverage, and cost. Include responses from the same case under different assignments.
4. **Discussion** Bound conclusions to the tested guide realizations, workflows, and configurations. Relate any outcome differences to observable actions and discuss sensitivity to guide wording.[^project-outline]

## PaperOrchestra inputs

The benchmark project contains `raw_materials/idea_sparse.md` and `raw_materials/experimental_log.md`, the default input names in PaperOrchestra's CLI. Use the workflow run's JSON for the experiments log. The simulator's report command can produce a run-specific log and CSV tables. Add verified literature, methods details, completed model results, and figure source data before generating the manuscript.[^project-outline][^paper-orchestra]

The [runner snapshot](runner-snapshot.json) supplies engineering checks for this draft. Collect held-out model results, judge calibration, and the cost and effort measurements in the [model comparison](models.md) before writing effect estimates or conclusions.[^project-outline]

[^project-outline]: The benchmark project’s paper outline and raw materials.
[^stavanger-pairs]: [Kvalvaag and Nikolaichuk thesis](https://uis.brage.unit.no/uis-xmlui/bitstream/handle/11250/3206855/no.uis%3Ainspera%3A317760201%3A120690869.pdf?isAllowed=y&sequence=1).
[^memo]: [MeMo v1](https://arxiv.org/abs/2402.18252v1).
[^self-discover]: [SELF-DISCOVER](https://proceedings.neurips.cc/paper_files/paper/2024/hash/e41efb03e20ca3c231940a3c6917ef6f-Abstract-Conference.html).
[^skillsbench]: [SkillsBench v4](https://arxiv.org/abs/2602.12670v4).
[^skill-utility]: [Agent Skills’ Downstream Utility v2, organization experiment](https://arxiv.org/html/2610.08875v2#S3.SS6).
[^skillcomposer]: [SkillComposer v1](https://arxiv.org/abs/2606.32025v1).
[^tool-sandbox]: [ToolSandbox](https://aclanthology.org/2025.findings-naacl.65/).
[^paper-orchestra]: [PaperOrchestra CLI](https://github.com/google-research/paper-orchestra/blob/main/paper_writing_cli.py).

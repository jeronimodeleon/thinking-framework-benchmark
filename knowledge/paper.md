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
    resource: https://arxiv.org/abs/2402.18252
    title: Towards Generalist Prompting for Large Language Models by Mental Models
  - id: self-discover
    resource: https://proceedings.neurips.cc/paper_files/paper/2024/hash/e41efb03e20ca3c231940a3c6917ef6f-Abstract-Conference.html
    title: Self-Discover Large Language Models Self-Compose Reasoning Structures
  - id: skillsbench
    resource: https://arxiv.org/abs/2602.12670
    title: SkillsBench
  - id: skill-utility
    resource: https://arxiv.org/abs/2610.08875
    title: An Empirical Study of Agent Skills' Downstream Utility
  - id: tool-sandbox
    resource: https://aclanthology.org/2025.findings-naacl.65/
    title: ToolSandbox
  - id: paper-orchestra
    resource: https://github.com/google-research/paper-orchestra/blob/main/paper_writing_cli.py
    title: PaperOrchestra raw materials interface
---

**Working title** How the Order of Human Thinking Frameworks Affects Tool Using Agents

Frame the contribution as a controlled benchmark of named, reusable thinking frameworks in agent workflows. The same cases, inputs, and graders appear across conditions. Reverse the pair, compare with single guides and generic guidance, and connect any outcome change to observed decisions or handoffs. See [experiment design](experiment.md) and [evaluation and reproducibility](evaluation.md).[^project-outline]

## Prior work to position against

- A University of Stavanger bachelor’s thesis compared written decision questions under baseline, one mental model, two mental models, and a general reasoning prompt. Its results depended on the method of grading. This is a direct precedent for the prompt comparison.[^stavanger-pairs]
- MeMo prompted models to choose mental models and used first principles and inversion as examples. SELF-DISCOVER selected and composed reasoning modules for tasks. These papers motivate examining what happens when the order is assigned explicitly.[^memo][^self-discover]
- SkillsBench measures tool-using agent outcomes with and without provided procedural skills. Cheng et al. also examined how arranging skills affects execution. ToolSandbox provides a precedent for grading both intermediate milestones and final outcomes on different valid paths.[^skillsbench][^skill-utility][^tool-sandbox]

## Manuscript structure

1. **Introduction** State the practical questions about framework usefulness, composition, and order. Specify the study scope in terms of the tested workflows, cards, and models.
2. **Methods** Describe matched conditions, local evidence, the first and final guide slots, model and judge versions, and outcome and process metrics. State the holdout and primary contrast.
3. **Results** Report each model's generic baseline, paired framework lift, reverse-order contrast, judged coverage, and cost. Use a paired effect plot and a few traces where the same case led to different choices.
4. **Discussion** Explain when the cards helped, had small effects, or added overhead. Document how judge agreement, case breadth, and framework wording limit the claims.[^project-outline]

## PaperOrchestra inputs

The benchmark project contains `raw_materials/idea_sparse.md` and `raw_materials/experimental_log.md`, the default input names in PaperOrchestra's CLI. Use the workflow run's JSON for the experiments log. The simulator's report command can produce a run-specific log and CSV tables. Add verified literature, methods details, completed model results, and figure source data before generating the manuscript.[^project-outline][^paper-orchestra]

The [runner snapshot](runner-snapshot.json) supplies engineering checks for this draft. Collect held-out model results, judge calibration, and the cost and effort measurements in the [model comparison](models.md) before writing effect estimates or conclusions.[^project-outline]

[^project-outline]: The benchmark project’s paper outline and raw materials.
[^stavanger-pairs]: [Kvalvaag and Nikolaichuk thesis](https://uis.brage.unit.no/uis-xmlui/bitstream/handle/11250/3206855/no.uis%3Ainspera%3A317760201%3A120690869.pdf?isAllowed=y&sequence=1).
[^memo]: [MeMo](https://arxiv.org/abs/2402.18252).
[^self-discover]: [SELF-DISCOVER](https://proceedings.neurips.cc/paper_files/paper/2024/hash/e41efb03e20ca3c231940a3c6917ef6f-Abstract-Conference.html).
[^skillsbench]: [SkillsBench](https://arxiv.org/abs/2602.12670).
[^skill-utility]: [Agent Skills’ Downstream Utility](https://arxiv.org/abs/2610.08875).
[^tool-sandbox]: [ToolSandbox](https://aclanthology.org/2025.findings-naacl.65/).
[^paper-orchestra]: [PaperOrchestra CLI](https://github.com/google-research/paper-orchestra/blob/main/paper_writing_cli.py).

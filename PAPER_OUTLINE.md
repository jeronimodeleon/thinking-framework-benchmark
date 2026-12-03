# Paper Outline for Order Effects in Agent Thinking Frameworks

**Working title** How the Order of Human Thinking Frameworks Affects Tool Using Agents

**Research question** On matched tool-using tasks, when does presenting a framework, combining frameworks, or reversing their order change what an agent does and how well the task turns out?

## Abstract

Introduce the practical problem, the matched scenario design, and the framework order intervention. Describe the repo-local workflows and how their answers and decisions are scored. Add effect estimates and uncertainty after confirmation.

## Introduction

Explain why a framework can influence the evidence an agent seeks and the decision it makes. Motivate examining both card choice and placement. Define the contribution as a reusable benchmark with matched controls, case-specific outcome scoring, and recorded decision traces.

## Related work

- Mental-model prompts and written decision quality. A prior thesis compared the same questions under baseline, single-model, and two-model prompts. MeMo supplied the concept of mental models and let the LLM select an approach. The present design assigns named guides in matched simulator runs. [Kvalvaag and Nikolaichuk](https://uis.brage.unit.no/uis-xmlui/bitstream/handle/11250/3206855/no.uis%3Ainspera%3A317760201%3A120690869.pdf?isAllowed=y&sequence=1), [Guan et al.](https://arxiv.org/abs/2402.18252)
- Composition and agent skills. SELF-DISCOVER composes modules into a task-level reasoning structure. SkillsBench measures executable task outcomes with supplied procedural skills. Cheng et al. compare how arranging the same skills changes their utility. [Zhou et al.](https://proceedings.neurips.cc/paper_files/paper/2024/hash/e41efb03e20ca3c231940a3c6917ef6f-Abstract-Conference.html), [SkillsBench](https://arxiv.org/abs/2602.12670), [Cheng et al.](https://arxiv.org/abs/2610.08875)
- Stateful evaluation. Use the distinctions between end-state grading, intermediate milestones, and trial reliability to motivate the measurement design. [τ-bench](https://arxiv.org/abs/2406.12045), [ToolSandbox](https://aclanthology.org/2025.findings-naacl.65/)

## Benchmark and methods

Document the cards, scenario construction, model versions, matched schedule, and workflow traces. Explain the case rubrics, the judge's available inputs, and the deterministic routing checks. If the support desk is evaluated, describe its simulator outcomes. State the primary contrast and the held-out analysis before listing exploratory comparisons.

## Results

- Table of rubric scores, judged coverage, and correct route choices by workflow and condition.
- Plot of paired outcome differences for A → B versus its reverse and each position-matched single.
- Plot of outcome against number of calls and latency. Include staffing and urgent service measures for any simulator runs.
- Two trace examples showing the same starting case, the evidence observed in each order, and the resulting interventions. Include a case where the reverse or generic condition performs better if one appears in the evaluation.

## Discussion and limitations

Distinguish the effect of supplying a guide in a particular pass from evidence that a decision exhibited the framework’s intended behavior. Discuss how results depend on card wording, the simulator’s affordances, the choice of cases and models, and the transition from planning before acting to workflows with feedback between actions.

## Reproducibility and writing workflow

Release the versioned cards and public cases, runner, graders, model settings, paired analysis, and figure source tables with the manuscript. Preserve held-out cases according to the study’s release plan. Prepare a study idea and results log for outlining, check related work against the published papers, draft sections from the logs, and generate plots from the exported data. The starter kit’s `report` command produces materials in the naming convention expected by PaperOrchestra. [PaperOrchestra](https://github.com/google-research/paper-orchestra)

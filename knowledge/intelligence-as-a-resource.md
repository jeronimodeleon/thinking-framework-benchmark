---
type: Research Review
title: Intelligence as a resource
description: Relates Google DeepMind’s intelligence research to guide assignment and evidence handoffs.
status: draft
tags: [agent-orchestration, related-work, evidence, experiment-design]
generated: { by: "codex/gpt-6", at: "2026-12-06T11:41:26Z" }
sources:
  - id: resource-paper
    resource: https://arxiv.org/html/2612.04545v1
    title: Intelligence as a Resource
  - id: patchwork
    resource: https://www.nature.com/articles/s41467-026-79141-0
    title: "Patchwork AGI: a safety framework"
  - id: organization
    resource: https://arxiv.org/abs/2611.05417
    title: Organizing Intelligence
  - id: cognitive-profile
    resource: https://arxiv.org/abs/2605.28405
    title: "Measuring Progress Toward AGI: A Cognitive Framework"
  - id: runner
    resource: https://github.com/jeronimodeleon/thinking-framework-benchmark/blob/52e1b532760c2451b2b365f22fa43cef08dbf88e/workflow_eval.py
    title: Workflow runner at the revision used in the scripted handoff audit
  - id: snapshot
    resource: /runner-snapshot.json
    title: Matched research split plans and scripted checks
---

Sébastien Krier of Google DeepMind submitted *Intelligence as a Resource* on December 2, 2026. The conceptual preprint develops a view of AI systems as cooperating services with defined tasks. It emphasizes how inputs, resources, state, and interfaces shape the behavior of a composed system. The related *Patchwork AGI* perspective, published in *Nature Communications* on November 30, frames collective capabilities and safety as properties of the full system of agents and tools.[^resource-paper][^patchwork]

The benchmark's unit of evaluation is a model configuration operating under specified stage roles, tools, evidence access, call budgets, and guide assignments. A stage-assignment contrast changes which guide each role receives. Imas, Koh, and Legg's theoretical distinction between competence and coordination motivates holding the model and workflow fixed while testing guide assignment. An orchestration comparison needs its own matched assignment and resource accounting.[^resource-paper][^organization]

## Measure what crosses the handoff

In the parallel triage case, each worker reads one trial register. The decision stage receives their notes. A scripted audit on `triage-replication-below-threshold` supplied notes that only acknowledged reading R1 and R2. The final-stage input included no replication value. An injected answer with the correct shortlist, action, and citation IDs passed the objective check. The check confirms source availability across the trajectory. A handoff diagnostic can establish whether the decision stage received the decisive fact.[^runner]

Use the existing threshold variants for a matched pilot. Keep both variants in every condition and retain the current objective endpoint. Both workers receive the early guide and the decision stage receives the late guide. The four-trajectory plan for exchanging first-principles thinking and inversion uses 12 planned candidate calls at one repeat.[^snapshot]

| Measurement | Definition for this case family |
| --- | --- |
| Evidence access | Record which worker received R2. |
| Handoff completeness | Check whether the notes delivered to the decision stage identify T12, R2, and the correct replication gain of five or four percentage points. |
| Task outcome | Check the exact eligible shortlist, rollout decision, and required citations. Retain precision and recall for the shortlist. |

Code the handoff from the saved notes using the case reference and with condition labels withheld. A focused hypothesis is that giving first-principles guidance to workers improves transfer of the decisive replication fact and that inversion at the final stage reduces inclusion of disqualified interventions. The reverse assignment tests whether the workflow benefits more from the opposite division of work. The two measurements show whether the fact reached the decision stage and whether the final decision agrees with the evidence.[^runner][^resource-paper]

If the pilot finds recurring omissions, an additional matched replay can supply the correct replication fact in notes derived from the two registers with the other evidence fixed. That intervention estimates the effect of supplying the fact in the selected workflow. Treat these two threshold variants as one diagnostic family. Estimate differences on new independent families before making broader claims, and report the resulting profile of decisions, citations, and handoffs. Burnell et al. motivate targeted, held-out measurements and explicit uncertainty for claims about capabilities.[^cognitive-profile][^snapshot]

The [research updates](intelligence-review.md) give the four-review synthesis, acceptance checks, and call budgets.

[^resource-paper]: [Intelligence as a Resource, arXiv v1](https://arxiv.org/html/2612.04545v1), especially sections 1.2 and 4.4.
[^patchwork]: [Patchwork AGI: a safety framework](https://www.nature.com/articles/s41467-026-79141-0).
[^organization]: [Organizing Intelligence](https://arxiv.org/abs/2611.05417).
[^cognitive-profile]: [Measuring Progress Toward AGI: A Cognitive Framework](https://arxiv.org/abs/2605.28405).
[^runner]: [Workflow runner used in the scripted audit](https://github.com/jeronimodeleon/thinking-framework-benchmark/blob/52e1b532760c2451b2b365f22fa43cef08dbf88e/workflow_eval.py). The completion stub returned a source acknowledgement at each worker stage and supplied the reference decision and shortlist at the final stage.
[^snapshot]: [Runner snapshot](runner-snapshot.json).

---
type: Scenario Catalog
title: Business workflow suite
description: Describes the implemented workflow cases and ten proposed business scenarios.
status: draft
tags: [scenarios, business-workflows, agent-orchestration]
generated: { by: "codex/gpt-6", at: "2026-12-31T12:45:00Z" }
sources:
  - id: runner-snapshot
    resource: /runner-snapshot.json
    title: Implemented cases and workflow shapes
  - id: project-discussion
    resource: Author and assistant discussion about local business and strategy scenarios
    title: Business case requirements and proposals
  - id: langchain-survey
    resource: https://www.langchain.com/state-of-agent-engineering
    title: State of AI Agents survey
  - id: mckinsey-survey
    resource: https://www.mckinsey.com/capabilities/quantumblack/our-insights/the-state-of-ai
    title: The state of AI in 2026
  - id: anthropic-survey
    resource: https://resources.anthropic.com/hubfs/The%202026%20State%20of%20AI%20Agents%20Report.pdf
    title: The 2026 State of AI Agents Report
---

The benchmark exercises decisions within actual agent workflows. Each case uses a short fictional brief and local evidence. Actions and handoffs are observable and scoring can finish with the run. Research and strategy cases use controlled evidence and fixed decision criteria. The investment case screens companies against a mandate using supplied figures.[^project-discussion][^runner-snapshot]

## Implemented workflow cases

| Case ID | Orchestration | Decision or outcome |
| --- | --- | --- |
| `investment-screen` | Sequence | An analyst passes notes to a final decision maker, who selects an eligible fictional company or defers. |
| `supplier-certificate` | Specialist handoff | The routing agent picks the specialist who can check an unresolved certificate. |
| `supplier-certificate-current` | Specialist handoff | The same documentation route yields a current certificate, which makes approval appropriate. |
| `supplier-delivery` | Specialist handoff | The delivery date is unresolved instead, so the logistics specialist has the controlling evidence. |
| `vendor-research` | Parallel research and synthesis | Two workers read different sources and the final agent reconciles eligibility and price. |
| `bookstore-idea` | Draft, critique, and revision | The agent formulates two offers, receives a critique, and proposes a measurable pilot within the founder's limits. |

The three supplier cases share one base family. The separate support desk simulator has eight cases in four base groups. They exercise routing defects, demand surges, faster or slower audits, and a cosmetic rename. The simulator advances after the final intervention and scores service and staffing outcomes. The [evaluation playbook](evaluation.md) gives the measures.[^runner-snapshot]

The optional research split reuses parallel research and synthesis. Its two triage cases share a base family and differ in one replication result. The final agent returns an eligible shortlist and a rollout decision. The [research agent review](research-agents.md) describes the fixture and its diagnostic use.[^runner-snapshot]

The goal layout study uses two source readers and a final decision stage. Six independent development families cover the refund window, replacement inventory reservations, sales consent, the priority of speed versus cost, partial invoice payment, and duplicate settlement. Each family has two variants linked by a change to one evidentiary fact. The judge sees the same canonical task in each layout. [Study plan](experiment.md#goal-layout-study)

The context-building study uses sequential extraction and verification before a fixed final decision stage. Both passes read the source records and transmit structured claims. The paired development cases encode triage replication, refund eligibility, and invoice payment so source values can be scored on each pass. [Study plan](experiment.md#context-building-study)

## Matched orchestration cases

The [fixed-receiver studies](orchestration.md) reuse the two variants in each family for every pattern. The ten decisions cover customer address correction, sales discount delegation, freight surcharges, component substitution, overflow staging, survey eligibility, translation funding, a simulated investment rebalance, venue insurance and a market test. The support experiment separately uses four paired simulator families.

## Proposed business coverage

The ten areas below describe coverage targets for the benchmark. Customer service led primary use cases in LangChain's sample. McKinsey's respondents most often reported scaling agents in IT, knowledge management, and software engineering. Anthropic's survey highlighted expected impact in customer service, marketing and sales, software development, and operations. The selection spans different decisions and outcomes the repo can grade.[^langchain-survey][^mckinsey-survey][^anthropic-survey][^project-discussion]

| Business area | Local workflow to build | Outcome |
| --- | --- | --- |
| Customer service | Look up an order, apply the return policy, and resolve or hand off the request. | Correct remedy and escalation with the necessary facts. |
| Sales | Qualify three leads from CRM notes and draft a next step for the best lead. | Correct prioritization and a grounded follow-up draft. |
| IT help desk | Read a service notice and access policy, then route a fictional access request. | Correct diagnosis and an authorized next action. |
| Research and knowledge management | Assign two source checks and reconcile conflicting evidence in a decision brief. | Key evidence covered, citations supported, and conclusion grounded. |
| Software engineering | Propose a fix to a data import rule, receive test feedback, and revise. | Checks passed on new and existing examples. |
| Finance operations | Reconcile an invoice against a purchase order, receipt records, and payment history. | Correct approve or hold decision, amount, and duplicate check. |
| Procurement | Compare supplier quotes and ask one specialist about a missing requirement. | Correct specialist, controlling evidence, and feasible supplier choice. |
| Marketing | Draft two campaign ideas, receive a critique, and specify a test for one. | Audience fit, feasibility, and a measurable proceed threshold. |
| HR onboarding | Build a checklist and route a request whose access approval is pending. | Correct prerequisites, owners, deadlines, and approval handling. |
| Order fulfillment | Make a shipping plan, receive a scripted carrier delay, and revise it. | Feasible revised plan with on-time deliveries and costs within the limit. |

Procurement can extend the existing handoff cases, marketing can adapt the bookstore revision pattern, and internal research can build on the vendor synthesis case. A small act-and-update fixture is the clearest addition to the lightweight runner. Give the agent a local observation after a reversible pilot and score whether it expands, revises, or stops.[^project-discussion]

For customer service, inversion suggests checking what could make a refund invalid. For sales, first principles and opportunity cost suggest checking qualification before prioritizing attention. For a pilot with new evidence, Bayesian updating and reversibility suggest measuring the revised choice and the scope of the commitment. These are testable hypotheses. Every condition still receives the same cases and rubric. See the [framework library](frameworks.md) and [experiment design](experiment.md).[^project-discussion]

[^runner-snapshot]: [Runner snapshot](runner-snapshot.json).
[^project-discussion]: Business case requirements and proposals from the project discussion.
[^langchain-survey]: [State of AI Agents survey](https://www.langchain.com/state-of-agent-engineering).
[^mckinsey-survey]: [The state of AI in 2026](https://www.mckinsey.com/capabilities/quantumblack/our-insights/the-state-of-ai).
[^anthropic-survey]: [The 2026 State of AI Agents Report](https://resources.anthropic.com/hubfs/The%202026%20State%20of%20AI%20Agents%20Report.pdf).

---
type: Reference
title: Framework library
description: Records the twelve draft framework cards and the selected pairs.
status: draft
tags: [thinking-frameworks, context, conditions]
generated: { by: "codex/gpt-6", at: "2026-12-01T15:02:44Z" }
sources:
  - id: runner-snapshot
    resource: /runner-snapshot.json
    title: Framework IDs and screening pairs captured from the starter kit
  - id: working-cards
    resource: Draft guidance in benchmark project data/frameworks.json
    title: Framework wording used by the runner
  - id: project-discussion
    resource: Author and assistant discussion about the Human Thinking Frameworks benchmark
    title: Framework selection and comparison design
---

The library contains twelve draft cards. The runner reads each card's title, applicability, method, and limit from `data/frameworks.json`. Generic decision guidance is an active control in the same format. Review the cards against the author's definitions before a book-specific study.[^working-cards][^project-discussion]

| Card | Runner ID | Decision behavior the card is meant to encourage |
| --- | --- | --- |
| First-principles thinking | `first_principles` | Rebuild feasible options from facts and constraints. |
| Inversion | `inversion` | Work backward from a plausible failure and check its cause. |
| Second-order thinking | `second_order` | Follow downstream consequences through time or shared resources. |
| Bayesian updating | `bayesian_updating` | Revise confidence when evidence distinguishes competing explanations. |
| Reversibility | `reversibility` | Compare the cost of undoing or delaying each action. |
| Opportunity cost | `opportunity_cost` | Account for the best feasible use of a scarce resource that the chosen action gives up. |
| Expected-value reasoning | `expected_value` | Weigh plausible outcomes by probabilities and apply hard constraints. |
| Sensitivity analysis | `sensitivity_analysis` | Check which uncertain input could change the preferred action. |
| Causal reasoning | `causal_reasoning` | Link an observation to plausible mechanisms and test what would distinguish them. |
| Analogical reasoning | `analogical_reasoning` | Adapt a relevant comparison and check where it breaks. |
| Systems thinking | `systems_thinking` | Trace flows, delays, and feedback across connected parts of the system. |
| Minimax regret | `minimax_regret` | Choose the feasible action with the smallest worst-case shortfall against each state's best action. |

The identifiers and summaries reflect the shipped cards.[^runner-snapshot][^working-cards]

## Pair coverage

The quick and focal workflow modes default to first-principles thinking and inversion. The screen runs the following twelve pairs in both orders. Every framework has two partners in the screen. With the separate quick and focal pair, the preset designs cover thirteen distinct pairs. The [experiment design](experiment.md) gives the controls and counts.[^runner-snapshot]

| Screening pair | Screening pair |
| --- | --- |
| Bayesian updating and reversibility | Bayesian updating and expected-value reasoning |
| Inversion and second-order thinking | Reversibility and sensitivity analysis |
| First-principles thinking and opportunity cost | Inversion and causal reasoning |
| Causal reasoning and systems thinking | Second-order thinking and systems thinking |
| Analogical reasoning and sensitivity analysis | First-principles thinking and analogical reasoning |
| Expected-value reasoning and minimax regret | Opportunity cost and minimax regret |

Use an alignment hypothesis to say what a card could change, such as which supplier check an agent chooses. The same cases still go to every condition. See [business workflow suite](workflows.md).[^project-discussion]

[^runner-snapshot]: [Runner snapshot](runner-snapshot.json).
[^working-cards]: The draft cards in the benchmark project's `data/frameworks.json`.
[^project-discussion]: Framework selection and comparison design from the project discussion.

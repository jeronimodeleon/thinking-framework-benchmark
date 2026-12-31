---
type: Experiment Protocol
title: Model comparison
description: Tests whether a less expensive model with staged reasoning guides can outperform a flagship model on ten paired decisions.
status: draft
tags: [models, reasoning-effort, cost, evidence]
generated: { by: "codex/gpt-6", at: "2026-12-31T13:12:00Z" }
sources:
  - id: runner-snapshot
    resource: /runner-snapshot.json
    title: Runner fingerprints, scheduled comparisons and scripted checks
  - id: luna
    resource: https://developers.openai.com/api/docs/models/gpt-6-luna/
    title: GPT-6 Luna model card
  - id: astra
    resource: https://developers.openai.com/api/docs/models/gpt-6.3-astra/
    title: GPT-6.3 Astra model card
  - id: pricing
    resource: https://developers.openai.com/api/docs/pricing/
    title: OpenAI standard short-context text token pricing
  - id: skillsbench
    resource: https://arxiv.org/abs/2602.12670v4
    title: SkillsBench Benchmarking How Well Agent Skills Work Across Diverse Tasks
  - id: agents-that-matter
    resource: https://arxiv.org/abs/2407.01502
    title: AI Agents That Matter
---

## Question and primary comparison

Can first principles followed by inversion help the lower-cost model make more correct decisions than a flagship model given the same number of generic passes? First principles may help the extractor identify the prerequisites of a decision. Inversion may help the verifier recover contrary evidence that would block the proposed action. The same prompts could increase omissions or unnecessary deferral. Measure both possibilities on the [ten paired families](experiment.md#context-calibration-pilot).[^runner-snapshot]

The two default configurations are GPT-6 Luna (`small`) and GPT-6.3 Astra (`frontier`). These names describe product tiers. The comparison cannot isolate parameter count, training date or architecture. Both support structured outputs and low reasoning effort on the Responses API. Both have a 1,200-token output cap per call in this study. Model IDs may resolve to new versions. Retain the requested and returned identities.[^luna][^astra]

| Model | Generic → generic | First principles → inversion |
| --- | --- | --- |
| Luna | A | B |
| Astra | C | D |

Each cell contains the same 20 variants. A family passes when its two decisions and any required finding sets are exact. Compute contrasts on matched family and repeat pairs and average repeated differences within family, then across families. One complete repeat has ten independent units for analysis. Pairing by family preserves both sides of a decision change.[^runner-snapshot]

| Estimate | Interpretation |
| --- | --- |
| **B − C** | Primary difference in the fraction of families passed. Positive values favor guided Luna over generic Astra. |
| B − A and D − C | Improvement from the sequence within each model. |
| A − C and B − D | Configuration differences when both models receive the same guides. |
| (B − A) − (D − C) | Additional benefit for Luna. A positive value can occur while B remains below C. |

A positive B − C alone cannot establish that guidance caused the advantage. Inspect A − C and B − A before attributing a change in rank to guidance. Compare guided systems on cost per successful family as well as quality. Prior work motivates testing differences across configurations and reporting resources alongside accuracy.[^skillsbench][^agents-that-matter]

## Scope and schedule

Both models run every sequence end to end. The first pass extracts from the full records. Each later pass sees those records and only the preceding claims. The third pass repeats verification. Each guide appears in one pass. Each packet allows at most six claims and 2,048 serialized bytes. The final agent receives the common task, generic guide, decision options, answer schema and the last packet. The final model stays fixed across guide assignments within each row of the table. To study builders with a single shared final model, use the separate [fixed-receiver design](orchestration.md).[^runner-snapshot]

The core suite takes 240 calls. Expanded contains the entire core design and takes 1,640 calls. It uses five named frameworks plus generic guidance. The following sequences run for **each** model. Arrows denote successive calls. Every sequence ends with one additional generic decision call.[^runner-snapshot]

| Evidence passes | Generic reference | Other assignments |
| --- | --- | --- |
| 1 | Generic | First principles |
| 2 | Generic → generic | First principles → inversion, inversion → first principles, first principles → generic, generic → inversion, first principles → sensitivity analysis, analysis of competing hypotheses (ACH) → Bayesian updating |
| 3 | Generic → generic → generic | First principles → inversion → generic, first principles → inversion → sensitivity analysis, first principles → sensitivity analysis → inversion |

Compare each guided sequence with generic guidance at the same depth. Reversing the pair changes which guide receives raw evidence alone. Swapping the final two guides in the longer chain tests order after a common first pass. Comparing sensitivity analysis with a generic third pass after the same pair tests the added guide. Comparing either longer chain with its two-pass prefix also changes the call budget. Prefix calls are fresh samples in each arm. Guide lengths can differ. Report token usage and measured time.[^runner-snapshot]

## Run and budget

Run from the repository root with Python 3.10 or later. The first three commands are offline. For a live preflight, supply `OPENAI_API_KEY` through the environment. Replace `expanded` with `core` throughout for the smaller design. Use `--repeats N` consistently for multiple repetitions. The seed randomizes scheduling within family and repeat blocks. It does not set provider sampling randomness.[^runner-snapshot]

```sh
python3 model_pilot.py cost --suite expanded
python3 model_pilot.py plan --suite expanded > expanded-plan.json
python3 model_pilot.py demo --suite expanded
python3 model_pilot.py run --suite expanded --preflight --output runs/expanded
python3 model_pilot.py run --suite expanded --resume --output runs/expanded
```

`--preflight` completes the first randomized family block, two variants at one repeat, including all assignments. It costs about $0.31 for core or $2.10 for expanded. Inspect the preflight for model availability, token exhaustion and usage coverage. Continuing the frozen schedule counts this block once. If the preflight leads to changing a guide, model or limit, start a fresh directory and disclose the tuning. A run without `--preflight` executes the entire suite.[^runner-snapshot]

| One repeat | Calls per model | Estimated input per model | Estimated output per model | Luna | Astra | Total | Total at output cap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Core | 120 | 78,000 | 60,000 | $0.04 | $3.02 | $3.06 | $6.46 |
| Expanded | 820 | 537,000 | 410,000 | $0.26 | $20.70 | $20.95 | $44.20 |

Totals use unrounded prices. The standard short-context rates recorded on 2026-12-31, in USD per million input, cached input and output tokens respectively, are $0.10, $0.01 and $0.50 for Luna and $8, $0.40 and $40 for Astra. Check the provider rates and access before a live run. To substitute another pair of OpenAI models, copy `data/model_pilot.json`, revise the requested IDs, rates, source, date and common settings, then pass `--config PATH` on all commands.[^pricing][^luna][^astra]

The input allowances are 600 tokens for extraction and final decision, 750 for each verification. In a scripted expanded run, the average serialized input plus JSON schema measured about 530, 650, 652 and 494 tokens for extraction, verification, recheck and final respectively. These are local approximations obtained by separately tokenizing the request and schema with `o200k_base` in `js-tiktoken` 1.0.21. Actual packet lengths and provider formatting vary. The central scenario assumes 500 billed output tokens per call including reasoning. The high-output scenario uses the full cap with the same estimated inputs. Neither scenario imposes a spending limit. Estimates assume full execution, uncached inputs, no retries and deterministic graders.[^runner-snapshot][^pricing]

## Reading the report

- `manifest.json` freezes the suite, settings, source and data fingerprints, randomized schedule and contrasts. `trial-*.json` retains requests, schemas, outputs, reported usage, timings and scores. The run directory contains model-generated text.
- In `report.json`, check `complete`, `statuses` and `model_audit`. A live comparison requires distinct stable reported identities matching the requested IDs or dated snapshots. `reported_usage_usd` prices only reported usage. Unpriced attempts remain visible. Missing cache details assume the full input rate. Reasoning tokens count once within output tokens. Reconcile actual charges with the provider.
- `primary` gives the matched family difference, wins, losses, ties, planned bounds and per-family effects. Invalid outputs count as failures. A request error pauses execution and leaves the affected outcome missing. Resume reuses recorded successes and invalid outputs. Retrying a request interrupted before receipt may incur another charge. A changed manifest prevents resume.
- `summaries` lists correct final actions, citation-sensitive scores, agreement with the received claims, unsupported approvals, avoidable deferrals and the joint action and packet score. `context.passes` shows required-fact recall and decisive evidence delivered at each pass. `adjacent_transitions` counts retained, lost and restored facts between adjacent valid packets in three-pass chains.
- `contrasts` gives model and guide differences. `handoff_to_final` aligns the packet reaching the decision step even when depth differs. An invalid upstream output that prevents delivery counts as no packet. A transport failure leaves delivery unknown. Successful decisions after incomplete handoffs merit separate inspection.[^runner-snapshot]

Ten public families provide a calibration study. One discordant family moves the primary estimate by ten percentage points at one repeat. For complete verified comparisons between two arms, the conservative 95% Hoeffding interval assumes independent families. Repeats change the precision within each family. All secondary comparisons, including the best observed chain, are exploratory. Freeze any selected sequence and confirm on independently authored families. A tie cannot establish equivalence. Handoff evidence describes observable behavior and cannot identify a transformer attention mechanism. A later study could vary reasoning effort within a fixed checkpoint.[^runner-snapshot]

[^runner-snapshot]: [Runner snapshot](runner-snapshot.json).
[^luna]: [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna/).
[^astra]: [GPT-6.3 Astra](https://developers.openai.com/api/docs/models/gpt-6.3-astra/).
[^pricing]: [OpenAI API pricing](https://developers.openai.com/api/docs/pricing/).
[^skillsbench]: [SkillsBench v4](https://arxiv.org/abs/2602.12670v4).
[^agents-that-matter]: [AI Agents That Matter](https://arxiv.org/abs/2407.01502).

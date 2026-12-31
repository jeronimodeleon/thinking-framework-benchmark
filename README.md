# Thinking Framework Benchmark

This benchmark evaluates assignments of human reasoning guides to fixed stages of small LLM workflows. Each condition starts from the same case and evidence, with a fixed workflow and scoring rule. The support desk track also evaluates choices in a stateful simulator.

The library contains 12 draft thinking frameworks and a thirteenth card based on Richards J. Heuer, Jr.’s Analysis of Competing Hypotheses (ACH). Generic guidance is a separate active control. Review the original cards against the book before making book-specific claims.

## Can a smaller model beat a frontier model with better guidance?

The [model comparison pilot](knowledge/models.md) runs the same 20 cases through two models. The primary comparison is **GPT-6 Luna with first principles → inversion versus GPT-6.3 Astra with generic → generic**. Both models also run the other assignment. Each model performs its own evidence passes and final decision. The final agent always receives generic guidance and sees only the last packet as evidence. Both case variants must receive the correct decision and any required findings for the family to pass.

Run from the repository root with Python 3.10 or later. These commands require no key or external package.

```sh
python3 model_pilot.py cost --suite expanded
python3 model_pilot.py plan --suite expanded > expanded-plan.json
python3 model_pilot.py demo --suite expanded
```

| Suite | Sequences per model | Trajectories | Calls | Estimated USD | USD at output cap |
| --- | ---: | ---: | ---: | ---: | ---: |
| `core` | 2 | 80 | 240 | $3.06 | $6.46 |
| `expanded` | 13 | 520 | 1,640 | $20.95 | $44.20 |

Choose one suite. The expanded schedule includes the core comparisons, reversed sequences, single-guide controls, sensitivity analysis, competing hypotheses → Bayesian updating, and three-pass chains. Every depth has a generic control. The original [four-workflow study](#compare-workflows-with-a-fixed-final-agent) remains separate.

Estimates cover one repeat at [OpenAI standard rates](https://developers.openai.com/api/docs/pricing/) recorded 2026-12-31. They assume 600–750 uncached input tokens per call and 500 billed output tokens including reasoning. The cap column holds the input estimate fixed and uses 1,200 output tokens per call. Actual charges depend on inputs, reasoning, cache hits, and retries. Both suites use code graders. Check model availability and rates in [the configuration](data/model_pilot.json) before spending. Pass `--config PATH` for a revised copy.

### Run the model comparison

Set `OPENAI_API_KEY` in the environment. The first command runs one complete family, about $2.10 for expanded or $0.31 for core. Inspect `report.json` for usage, invalid outputs and identity checks before resuming. The second command reuses the first family's responses. Use a fresh directory per suite.

```sh
python3 model_pilot.py run --suite expanded --preflight --output runs/expanded
python3 model_pilot.py run --suite expanded --output runs/expanded --resume
```

Read `runs/expanded/report.json`. A positive `primary.delta` favors guided Luna on the matched families. Check `complete`, `model_audit.distinct_and_stable`, the number of matched pairs and `model_audit.unpriced_attempts` first. The `guide_lift` contrasts show how much each model gains over its own generic control. The [measurement guide](knowledge/models.md#reading-the-report) explains handoff quality, uncertainty, order, depth, and cost. A scripted demo checks the runner only.

## Compare workflows with a fixed final agent

Run from the repository root with Python 3.10 or later. Start with the receiver check, then compare guide assignments within each workflow. These commands use the Python standard library and scripted responses. They make no provider calls.

```sh
python3 -m unittest
python3 workflow_eval.py demo --design receiver --output receiver-demo.json
python3 workflow_eval.py plan --design orchestration > orchestration-plan.json
python3 workflow_eval.py demo --design orchestration
python3 workflow_eval.py demo --design support
```

| Design | What changes | One repeat |
| --- | --- | ---: |
| `receiver` | Four controlled handoffs per family go directly to the final agent | 40 calls |
| `orchestration` | Ten paired families cross four patterns and three guide assignments | 240 trajectories, 840 calls |
| `support` | A tool choice and interpretation precede a fixed service intervention agent | 32 trajectories, 96 calls |

**Receiver calibration.** Use the same final model, generation settings and token cap in each comparison. A family passes when all four inputs yield the required decision and finding set. They contain a complete reference, a changed controlling value, an omitted prerequisite and an omitted irrelevant detail. Inspect `receiver.by_input`, `receiver.with_complete`, `receiver.both_deletions` and `receiver.all_four`. Select a family with `--case pilot-quote-delegation`. Add `--include-unknown` to append one extra call per family with the omitted field labeled unknown. It leaves the original four-input score unchanged. [Local model results](knowledge/orchestration.md#local-receiver-observations) · [Case controls](data/handoff_probes.json)

**Orchestration.** Every pattern compares generic → generic, first principles → inversion, and first principles → sensitivity analysis. The final model sees the same task, generic guide, schema and only the packet supplied by the previous stage. Select a subset with repeated `--workflow` flags. Use `--comparison primary` for just the first two assignments. Use `--pair ach bayesian_updating` to compare a custom pair with generic → generic.

| Pattern | Upstream roles | Calls per trajectory including final |
| --- | --- | ---: |
| `sequence` | Extract then verify against the same records | 3 |
| `handoff` | Route one unresolved field to a specialist who combines its record with the handoff | 3 |
| `parallel` | Two concurrent readers examine separate sources. A reconciler receives their combined claims | 4 |
| `review` | Draft, critique, then revise using a generic revision guide | 4 |

**Stateful support.** The first agent chooses one timed tool. The second interprets the observation for a generic final agent. Cross ACH at investigation with Bayesian updating at interpretation, each against generic guidance. Report service deadlines and staffing violations separately from the policy cases. The older multi-turn simulator remains available through `benchmark.py`.

### Run with a model

For hosted models, set the provider key in the environment and replace each placeholder with a pinned structured-output model ID. One provider may fill both roles. For example, a short sales preflight compares two specialist-routing conditions on two variants in 12 candidate calls.

```sh
python3 workflow_eval.py run --design receiver --model "openai:FINAL_ID" \
  --max-output-tokens 512 --output receiver.json
python3 workflow_eval.py run --design orchestration --workflow handoff --comparison primary \
  --case pilot-quote-delegation-within-cap --case pilot-quote-delegation-rate-unrecorded \
  --model "anthropic:BUILDER_ID" --final-model "openai:FINAL_ID" \
  --max-output-tokens 1200 --final-max-output-tokens 512 --output sales.json
python3 workflow_eval.py run --design support --case desk-03a --case desk-03b \
  --model "anthropic:BUILDER_ID" --final-model "openai:FINAL_ID" \
  --max-output-tokens 1200 --final-max-output-tokens 512 --output desk.json
```

Omitting `--final-model` uses `--model` throughout. The receiver inherits the builder limit unless `--final-max-output-tokens` is supplied. This lets the builders use 1,200 tokens while keeping the calibrated receiver at 512. Check upstream output validity before scaling. Recalibrate the receiver if you change its limit. Each fresh run needs a new output path. Repeat the same command with `--resume` to recover after a request failure. The receiver and support studies use deterministic scoring. Orchestration accepts an optional `--judge`. See [scoring, costs and interpretation](knowledge/orchestration.md).

### Reproduce the local receiver check

Run [llama.cpp b13368](https://github.com/ggml-org/llama.cpp/releases/tag/b13368) with the [pinned Qwen3-4B-Instruct-2507 Q4_K_M file](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/Qwen3-4B-Instruct-2507-Q4_K_M.gguf). The weight SHA-256 is `3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597`. The runtime and model weights are external dependencies.

```sh
llama-server --model /path/to/model.gguf --host 127.0.0.1 --port 18764 \
  --alias qwen3-4b-instruct-2507-q4km --threads 4 --threads-batch 4 \
  --n-gpu-layers 0 --ctx-size 4096 --parallel 1 --no-webui --reasoning off
```

In another terminal, run the following command from this checkout. The client uses loopback, temperature zero and sampling seed 2026. `LLAMA_CPP_PORT` defaults to 18764. The alias returned by the server must match the requested name. Verify the weights separately.

```sh
python3 workflow_eval.py run --design receiver --model llama.cpp:qwen3-4b-instruct-2507-q4km \
  --seed 2026 --max-output-tokens 512 --output receiver-4b.json
```

## Run the workflow benchmark

From this directory, use Python 3.10 or later. The scripted check runs with the standard library and needs no API key.

```sh
python3 workflow_eval.py demo
python3 workflow_eval.py plan
python3 -m unittest
```

| Workflow | Local cases |
| --- | --- |
| Sequence | Screen three fictional investments against a two-part mandate. |
| Specialist handoff | Choose who should resolve an unchecked certification or delivery date, then decide whether to approve the supplier. |
| Parallel research | Have two workers examine different documents and a final agent reconcile their findings. |
| Review and revision | Draft bookstore offers, ask a reviewer to flag a weakness, and revise the recommendation. |

The six development cases represent four independent case families. The default plan gives each case seven conditions with first-principles thinking and inversion as the focal pair. It includes generic guidance in both slots, each framework in each slot, and both stage assignments of the pair. The first guide goes to both workers in the parallel workflow. The default plan contains 42 trajectories, 98 candidate calls, and up to 42 judge calls.

For live evaluation, choose model IDs that support structured output and set the provider keys in your environment. Use `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` as needed. To try a single case, replace the two model identifiers in this command.

```sh
python3 workflow_eval.py run --case bookstore-idea \
  --model "openai:YOUR_MODEL_ID" --judge "anthropic:YOUR_JUDGE_MODEL_ID" \
  --output results.json
```

Use `--case` more than once to select several cases. The quick, focal, and screen designs default to the `development` split. Both `--model` and `--judge` accept either provider. The deterministic checks run with or without `--judge`. Use `--pair bayesian_updating reversibility` to change the focal pair, `--design focal` to include repeated and joint presentation, or `--design screen` to use the 55-condition framework screen. The `plan` command shows planned calls and contrasts before a live run.

Closed cases score the structured decision, required citation IDs, and citation access in code. The optional judge receives the final response and fixed reference evidence. Its request leaves out condition, candidate model, and trace metadata. Candidate attempts are saved before grading starts. Repeat a `run` command with `--resume` after an interruption. Use `grade` to score saved candidates separately. [Evaluation playbook](knowledge/evaluation.md)

## Run the context-building study

The `context` design puts guides on an extraction pass and a verification pass. Both read the same source records. Each forwards a bounded set of source, field, and value claims. The final decision stage receives the second packet as its evidence and uses generic guidance in every condition.

```sh
python3 workflow_eval.py plan --design context
python3 workflow_eval.py demo --design context --output context-demo.json
python3 workflow_eval.py replay context-demo.json --plan
```

One repeat has seven guide sequences, three matched case families, 42 trajectories, and 126 candidate calls. The runner scores decisive facts and complete packets after each pass, reports which facts were retained, gained, or lost, and compares exact final decisions. Use `--pair` to choose two framework cards. For a live run use `run --design context --model "openai:YOUR_MODEL_ID" --output context.json`. The context and action scores run in code. [Study design](knowledge/experiment.md#context-building-study)

## Run the 10-family context calibration pilot

The `context-pilot` design compares first principles → inversion with generic → generic on extraction and verification. The final decision stage uses the same model, instructions, generic guide, and answer schema within each case. Its only evidence is the verified packet. The public calibration set has 10 business case families, two variants per family, and 120 candidate calls per repeat. The primary outcome requires the correct action and any required finding set on both variants.

Preview the schedule and run the reference policy offline.

```sh
python3 workflow_eval.py plan --design context-pilot > pilot-plan.json
python3 workflow_eval.py demo --design context-pilot --output pilot-demo.json
```

Set `OPENAI_API_KEY` or `ANTHROPIC_API_KEY`, then replace the model argument with a pinned model ID that supports structured output. Both conditions use that model at every stage. The deterministic graders run by default.

```sh
python3 workflow_eval.py run --design context-pilot \
  --model "openai:YOUR_PINNED_MODEL_ID" --output pilot-run.json
```

Repeat the same command with `--resume` to continue after a request failure. For a 12-call preflight, add `--case pilot-address-change-open --case pilot-address-change-sealed`. The saved run contains the paired lift and win counts, packet-supported decision scores, delivered-fact recall, missing-outcome bounds, and resolved model checks. [Evaluation playbook](knowledge/evaluation.md#context-calibration-pilot)

Replay a saved run to remove or restore the controlling fact in the actual packet the final agent received. Where possible, the replay adds a comparable edit to an irrelevant claim. Use `--packet-stage verify` to test the extraction-to-verification handoff. Preview exact inputs and extra calls before starting.

```sh
python3 workflow_eval.py replay pilot-run.json --packet-stage final --plan
python3 workflow_eval.py replay pilot-run.json --packet-stage final --output pilot-final-replay.json
```

The same commands accept `pilot-demo.json` for offline verification. The [pilot fixtures](data/context_pilot_cases.json) contain the ten families and their reference decisions. [Study design](knowledge/experiment.md#context-calibration-pilot)

## Run the goal layout study

The `hierarchy` design crosses flat and nested goals with generic guidance and one fixed framework assignment. The same goal statements appear in both layouts. The default cases include six matched families in customer service, sales, and invoice approval. One repeat schedules 48 trajectories and 144 candidate calls. The primary endpoint requires correct action on both variants of each family under generic guidance.

```sh
python3 workflow_eval.py plan --design hierarchy
python3 workflow_eval.py demo --design hierarchy --output hierarchy-demo.json
python3 workflow_eval.py handoffs hierarchy-demo.json --output hierarchy-handoffs.json
```

Run a live pilot with `python3 workflow_eval.py run --design hierarchy --model "openai:YOUR_MODEL_ID" --output hierarchy.json`. Add an independent judge with `grade` when rubric scores are needed. Use `--comparison goal_layout` to schedule just the two generic arms. The result reports paired action success, hard-constraint violations, avoidable deferrals, and sensitivity to missing outcomes. [Study plan and budget](knowledge/experiment.md#goal-layout-study)

## Run the triage research pilot

The research split has two variants of one case family. It tests whether the agent changes its shortlist and rollout decision when T12's replication crosses the eligibility threshold. The stage-assignment plan uses 12 candidate calls per repeat. It scores the decision and shortlist on each variant and checks whether both are correct within each assignment and repeat.

```sh
python3 workflow_eval.py demo --split research --design focal \
  --comparison stage_assignment --output triage-demo.json
python3 workflow_eval.py handoffs triage-demo.json --output handoffs.json
python3 workflow_eval.py replay triage-demo.json --plan
python3 workflow_eval.py replay triage-demo.json --output replay-demo.json
```

The scripted responses verify execution and artifact formats. For live evidence, run the same plan with a pinned candidate model.

```sh
python3 workflow_eval.py run --split research --design focal \
  --comparison stage_assignment --model "openai:YOUR_MODEL_ID" --output triage.json
python3 workflow_eval.py grade triage.json --judge "anthropic:YOUR_JUDGE_MODEL_ID"
```

Use `handoffs triage.json --output handoffs.json` with a fresh filename to export the notes received by the final agent and six calibration examples. Set the `label` fields in a copy of the packet, then pass that copy to `handoffs triage.json --labels LABELED.json` to see agreement, coverage, and results by guide assignment. This requires zero model calls. Optional final-answer grading uses up to four judge calls. Controlled replay rebuilds both notes from fixture evidence in each treatment and varies only the controlling result. It uses up to eight final-stage calls. Inspect the paired inputs and exclusions with `replay triage.json --plan`. [Study protocol](PROTOCOL.md)

Edit `data/workflow_cases.json` to add cases and `data/frameworks.json` to revise the cards. Use `--case-file PATH --split SPLIT` to run a separate case set. Assign related cases the same `base_case` and `split`. Keep the task, evidence, and rubric fixed across conditions. [Confirmation protocol](knowledge/experiment.md)

## Run the support desk simulator

The simulator provides a state-based check of urgent response targets and staffing guardrails. Try it with the scripted reference adapter.

```sh
python3 benchmark.py demo
python3 benchmark.py run --design focal --repeats 1 \
  --agent "python3 example_adapter.py" --agent-id scripted-reference \
  --purpose verification --output verification.json
python3 benchmark.py report verification.json --paper-dir verification-paper
```

The simulator starts its adapter command once per turn. The command reads one request object from standard input and prints one reply object on standard output.

- The request contains the goal, current minute, stage guidance, prior observations, the first-pass handoff when available, and the allowed tools and actions. Both passes can read evidence. Pass two makes the intervention.
- Reply with `{"type":"read","tool":"audit_routing"}` to query an available tool. A read advances the simulator by the listed time and returns the observation on the following turn.
- Reply with `{"type":"finish","action":"rollback_pilot","note":"The pilot audit shows misrouted urgent tickets."}` to end a pass. The note is a short decision record with a 600-character cap.
- Optionally include a `usage` object with `input_tokens`, `output_tokens`, and `cost_usd` when the adapter can measure them. Missing measurements are recorded as null.
- A malformed response is scored as an invalid trial with a recorded hold fallback. Adapter process errors and timeouts stop the batch so they can be diagnosed.

The run bundle includes the scenario and condition IDs, repeat, event seed, tool observations, decisions, outcome, usage, elapsed time, and input and code fingerprints. The adapter receives the public case and tool observations. The runner owns the hidden scenario and the scoring.

To add another set of matched scenarios, keep each base case and its variants in the same split. The `--data` option can point to a versioned data directory containing `frameworks.json`, `scenarios.json`, and `study.json`. Select the split with `--split` and tag its purpose with `--purpose`. For example, the initial demo cases all belong to `development`.

## Study and paper materials

- [Study protocol](PROTOCOL.md) defines the treatment matrix, outcome graders, and confirmatory contrasts.
- [OKF documentation](knowledge/index.md) includes the methodology audit and the arXiv comparison.
- [Paper outline](PAPER_OUTLINE.md) connects the research questions to the analysis, figures, and related work.
- [Workflow cases](data/workflow_cases.json), [context-building cases](data/context_workflow_cases.json), [goal layout cases](data/goal_hierarchy_cases.json), [draft framework cards](data/frameworks.json), and [simulator cases](data/scenarios.json) hold the editable inputs.
- [PaperOrchestra inputs](raw_materials/) contain `idea_sparse.md` and `experimental_log.md`. Use the workflow run's JSON summary and paired comparisons when filling in the log. The simulator report command can create a run-specific log and CSV tables. [PaperOrchestra workflow](https://github.com/google-research/paper-orchestra)

The condition report includes three focal comparisons by default. To add another, use `--compare` with the exact condition IDs printed by `plan`. Quote IDs containing `->` in the shell.

```sh
python3 benchmark.py report verification.json \
  --compare 'bayesian_updating->reversibility' 'bayesian_updating->bayesian_updating'
```

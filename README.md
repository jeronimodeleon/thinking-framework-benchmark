# Thinking Framework Benchmark

This benchmark compares human thinking frameworks and their order on small agent workflows. Each condition gets the same case, evidence, workflow, and rubric. The cases live in this repository and can be scored as soon as they finish.

The 12 framework cards use draft definitions from the project discussion. Review them against the book before making book-specific claims.

## Run the workflow benchmark

From this directory, use Python 3.10 or later. The scripted check runs with the standard library and needs no API key.

```sh
python3 workflow_eval.py demo
python3 workflow_eval.py plan
```

| Workflow | Local cases |
| --- | --- |
| Sequence | Screen three fictional investments against a two-part mandate. |
| Specialist handoff | Choose who should resolve an unchecked certification or delivery date, then decide whether to approve the supplier. |
| Parallel research | Have two workers examine different documents and a final agent reconcile their findings. |
| Review and revision | Draft bookstore offers, ask a reviewer to flag a weakness, and revise the recommendation. |

The default plan gives every case seven conditions with first-principles thinking and inversion as the focal pair. It includes generic guidance in both slots, each framework in each slot, and both orders of the pair. The first framework is given to both workers in the parallel workflow. The reviewer's prompt is common to all conditions. The default plan contains 35 trajectories, 84 candidate calls, and 35 optional judge calls.

For live evaluation, choose model IDs that support structured output and set the provider keys in your environment. Use `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` as needed. To try a single case, replace the two model identifiers in this command.

```sh
python3 workflow_eval.py run --case bookstore-idea \
  --model "openai:YOUR_MODEL_ID" --judge "anthropic:YOUR_JUDGE_MODEL_ID" \
  --output results.json
```

Use `--case` more than once to select several cases. Omit it to run all five. Both `--model` and `--judge` accept either provider. Omit `--judge` to collect responses, stage traces, and routing checks for review. Use `--pair bayesian_updating reversibility` to change the focal pair, `--design focal` to add repeat and joint-context controls, or `--design screen` to use the 49-condition framework screen. The `plan` command shows the call count before a live run.

The judge sees the task, fixed evidence, case rubric, and final answer. It marks each criterion true or false. The runner holds back the model name, framework condition, and stage trace. It checks route choices in code and saves the final answers, traces, grades, and paired score differences in the output JSON. [OpenAI on agent skill evals](https://developers.openai.com/blog/eval-skills), [Anthropic on agent evals](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)

Edit `data/workflow_cases.json` to add cases and `data/frameworks.json` to revise the cards. Keep the task, evidence, and rubric fixed across the framework conditions.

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
- [Paper outline](PAPER_OUTLINE.md) connects the research questions to the analysis, figures, and related work.
- [Workflow cases](data/workflow_cases.json), [draft framework cards](data/frameworks.json), and [simulator cases](data/scenarios.json) hold the editable inputs.
- [PaperOrchestra inputs](raw_materials/) contain `idea_sparse.md` and `experimental_log.md`. Use the workflow run's JSON summary and paired comparisons when filling in the log. The simulator report command can create a run-specific log and CSV tables. [PaperOrchestra workflow](https://github.com/google-research/paper-orchestra)

The condition report includes three focal comparisons by default. To add another, use `--compare` with the exact condition IDs printed by `plan`. Quote IDs containing `->` in the shell.

```sh
python3 benchmark.py report verification.json \
  --compare 'bayesian_updating->reversibility' 'bayesian_updating->bayesian_updating'
```

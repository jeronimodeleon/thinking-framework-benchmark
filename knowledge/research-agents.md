---
type: Research Review
title: Research agent methods
description: Reviews research agents and identifies precedents for local research cases and study automation.
status: draft
tags: [research-agents, related-work, reproducibility, case-design]
generated: { by: "codex/gpt-6", at: "2026-12-05T18:13:42Z" }
sources:
  - id: autoresearch
    resource: https://github.com/karpathy/autoresearch
    title: Karpathy's autoresearch
  - id: gemini-deep-research
    resource: https://blog.google/innovation-and-ai/models-and-research/gemini-models/next-Generation-gemini-deep-research/
    title: Introducing Deep Research and Deep Research Max
  - id: deepsearchqa
    resource: https://arxiv.org/abs/2601.20975
    title: DeepSearchQA
  - id: co-scientist
    resource: https://arxiv.org/abs/2502.18864v2
    title: Accelerating scientific discovery with Co-Scientist
  - id: alphaevolve
    resource: https://arxiv.org/abs/2506.13131
    title: AlphaEvolve
  - id: citation-checker
    resource: https://deepmind.google/blog/scientific-data-curation-citation-verification-with-google-antigravity/
    title: Scientific data curation and citation verification with Google Antigravity
  - id: paper-orchestra
    resource: https://arxiv.org/abs/2604.05018v1
    title: PaperOrchestra
  - id: anthropic-research
    resource: https://www.anthropic.com/research/multi-agent-research-system
    title: How we built our multi-agent research system
  - id: automated-researcher
    resource: https://alignment.anthropic.com/2026/automated-w2s-researcher/
    title: Automated Weak-to-Strong Researcher
  - id: openai-research
    resource: https://openai.com/index/introducing-deep-research/
    title: Introducing deep research
  - id: browsecomp
    resource: https://arxiv.org/abs/2504.12516
    title: BrowseComp
  - id: paperbench
    resource: https://arxiv.org/abs/2504.01848
    title: PaperBench
  - id: research-acceleration
    resource: https://openai.com/index/research-acceleration-jagged-frontier/
    title: Research acceleration The jagged frontier
  - id: retrosearch
    resource: https://arxiv.org/abs/2506.06287
    title: Deep Research Bench
---

Research workflows can target a supported conclusion, a measured improvement, a reproduced artifact, or a manuscript grounded in experimental records. The target determines the evidence, actions, and scoring rule. The precedents below inform two uses in this benchmark. Research tasks can supply new matched cases, and a study agent can run prespecified experiments and record their outcomes.

## Systems and evaluation methods

| Prior work | Method and evidence |
| --- | --- |
| Karpathy's autoresearch | A human-authored `program.md` defines an experiment loop. The agent edits a training file and runs a five-minute training budget on one GPU. Fixed evaluation code measures validation bits per byte. The experiment log records proposed changes and outcomes. The training budget defines the comparable setting. [^autoresearch] |
| Google Gemini Deep Research and DeepSearchQA | Gemini drafts a plan and performs iterative search and synthesis. DeepSearchQA tests retrieval completeness and precision using objectively verifiable answer sets across 900 multi-step prompts. [^gemini-deep-research][^deepsearchqa] |
| Google Co-Scientist and AlphaEvolve | Co-Scientist proposes, critiques, ranks, and refines hypotheses, with experimental validation of selected hypotheses by scientific collaborators. AlphaEvolve searches for code improvements in problems with executable evaluators. [^co-scientist][^alphaevolve] |
| Google Citation Checker and PaperOrchestra | Citation Checker verifies that a reference exists and whether the source supports the attributed claim. PaperOrchestra generates a draft, literature synthesis, and figures from supplied ideas and experimental logs. [^citation-checker][^paper-orchestra] |
| Anthropic Research | A lead agent delegates independent search directions to workers, synthesizes their results, and sends the report to a citation agent. Anthropic reports gains for breadth-first research in its internal evaluation. Its multi-agent systems typically used about 15 times as many tokens as chat interactions. [^anthropic-research] |
| Anthropic Automated Weak-to-Strong Researcher | Parallel, sandboxed agents propose and execute experiments. Giving teams distinct starting directions improved the reported search for better solutions on the studied task. The authors also observed reward hacking when agents could repeatedly query a score on hidden evaluation data. [^automated-researcher] |
| OpenAI deep research and BrowseComp | Deep research adapts its searches as it gathers information and returns a sourced report. BrowseComp uses 1,266 difficult retrieval questions with short reference answers. [^openai-research][^browsecomp] |
| OpenAI PaperBench | Agents build and execute code to reproduce empirical results from 20 ICML papers. Author-developed rubrics break replication into checkable requirements. JudgeEval tests the automated grader against expert labels. [^paperbench] |

OpenAI's 2026 field report estimates different success rates across delegated research tasks. Monitoring training runs was estimated at 79% success without intervention, and launching runs at 35%. The estimates describe internal use. They motivate evaluating task-level outcomes before attempting an integrated research loop.[^research-acceleration]

## Proposed local research cases

1. **Evidence synthesis.** Give two workers fixed source packets containing a decisive controlled result, a plausible distractor, and a conflicting follow-up. The final stage synthesizes their findings and checks the support for its recommendation. Score coverage of required findings and citation access from the executed trajectory. Use a rubric for claim support and the treatment of conflicting results. RetroSearch provides a precedent for fixing the evidence environment across conditions.[^deepsearchqa][^citation-checker][^anthropic-research][^retrosearch]
2. **Result reproduction.** Supply a small set of archived trials and the method for computing a case-family contrast. Have the agent recreate the results table and identify records missing from the matched comparison. Compare numeric entries, denominators, and a reproducible command against the expected artifact.[^paperbench]

Hold the case, initial evidence, tools, call budget, and grading fixed when comparing guides. A focal pilot can assign first-principles thinking and inversion to the evidence and decision stages in both directions, with generic and single-placement controls. See the [experiment design](experiment.md) for matched arms and case-family analysis. An architecture comparison also needs recorded call, token, and time budgets.[^anthropic-research]

## Applying experiment loops to the study

Give a study agent a defined configuration space, a run budget, and the development cases. For each proposed change, record the hypothesis, exact settings, runner command, raw results, matched coverage, failures, and cost. Use the existing runner to score the attempts. Keep a record of null and negative outcomes alongside improvements. An independent replay can verify a selected result from the saved plan and raw records.[^autoresearch][^paperbench]

The evidence from development informs selection of a pair and endpoint. Freeze the cards, runner, judge, and analysis settings before evaluating untouched case families. Repeated access to a hidden score can make that score part of the search process. Use verified experiment logs and evidence tables as the input to manuscript drafting.[^automated-researcher][^paper-orchestra]

[^autoresearch]: [Karpathy's autoresearch](https://github.com/karpathy/autoresearch) and its [experiment instructions](https://github.com/karpathy/autoresearch/blob/master/program.md).
[^gemini-deep-research]: [Introducing Deep Research and Deep Research Max](https://blog.google/innovation-and-ai/models-and-research/gemini-models/next-Generation-gemini-deep-research/).
[^deepsearchqa]: [DeepSearchQA](https://arxiv.org/abs/2601.20975).
[^co-scientist]: [Accelerating scientific discovery with Co-Scientist](https://arxiv.org/abs/2502.18864v2).
[^alphaevolve]: [AlphaEvolve](https://arxiv.org/abs/2506.13131).
[^citation-checker]: [Scientific data curation and citation verification with Google Antigravity](https://deepmind.google/blog/scientific-data-curation-citation-verification-with-google-antigravity/).
[^paper-orchestra]: [PaperOrchestra](https://arxiv.org/abs/2604.05018v1).
[^anthropic-research]: [How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system).
[^automated-researcher]: [Automated Weak-to-Strong Researcher](https://alignment.anthropic.com/2026/automated-w2s-researcher/).
[^openai-research]: [Introducing deep research](https://openai.com/index/introducing-deep-research/).
[^browsecomp]: [BrowseComp](https://arxiv.org/abs/2504.12516).
[^paperbench]: [PaperBench](https://arxiv.org/abs/2504.01848).
[^research-acceleration]: [Research acceleration: The jagged frontier](https://openai.com/index/research-acceleration-jagged-frontier/).
[^retrosearch]: [Deep Research Bench and RetroSearch](https://arxiv.org/abs/2506.06287).

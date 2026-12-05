# Experimental Log

Study status **design and simulator development**.

The default workflow split has six fictional cases in four development families. The optional research split adds one family with two variants and records shortlist precision and recall. The workflow runner records the matched schedule, selected routes, stage handoffs, final decisions, citation checks, optional rubric grades, and matched case-family estimates. The support-desk simulator tracks service outcomes and staffing. The recorded checks are scripted harness verification.

Generate a run-specific experimental log and figure source tables with `python3 benchmark.py report RUN.json --paper-dir NEW_DIRECTORY`. Mark scripted verification separately from exploratory or confirmatory model runs. Populate the manuscript’s results only from completed evaluation runs.

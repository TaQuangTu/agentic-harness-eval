# Agentic Harness Evaluation (Claude Code plugin)

Score any AI/agentic application against a 23-dimension, 4-cluster,
5-level maturity canvas — with 8 go-live gates — and get a structured,
consistent report out the other end. Built so the *evaluation format* is
reusable across teams and apps, not tied to any one audit.

## What's inside

- `skills/evaluate-agentic-maturity/SKILL.md` — the canvas, the ladder, the
  workflow Claude follows when asked to assess an agentic app, and depth
  probes for memory/state, retrieval/RAG and architecture (the three subjects
  that most often sit at L2 while presenting as L4).
- `skills/produce-health-check-artefacts/SKILL.md` — what happens after
  scoring stops: building the Word report and the single-file HTML scroll
  story from the run record, plus the method lessons those artefacts depend
  on (the vocabulary-first sweep, the consistency gate, the scroll and
  overlap constraints).
- `engine/` — the generator behind that skill. `build_all.py` is the entry
  point; `verify.py` is the consistency gate that fails the build rather than
  shipping a stale number. Nothing here is engagement-specific.
- `engine/deck_audit.py` — the visual review step. Every one of `verify.py`'s
  checks is about a number, and none of them can see a label sliced off at the
  edge of a tile, so the audit ships *inside* the deck and runs in a browser at
  a width. Open the built deck with `?audit=stress` and it swaps in the longest
  labels the canvas can produce before measuring — which is the only run that
  catches the class of defect that made all eight go-live gate tiles cut the
  dimension name in half under real content while the build reported `0 failed`.
- `engine/contract.py` — what the engine requires of a content pack, read out of
  the engine's own AST rather than written down, so adding a read adds a
  requirement. It reports every missing name at once instead of one
  `AttributeError` per build, and `verify.py` holds `content-template` to the
  same contract — the pack nobody builds is the one that silently rots.
- `engine/canvas.py` — the canvas as the engine sees it, and the only place that
  answers "what level does this dimension have to reach". The bar used to be
  defined three times over: a literal `4` in the report's gate count, a
  `target_level` read in the deck, and a `.get("target_level") or 4` in the
  radar. They agreed only because every gate happens to target L4 today, so the
  first engagement profile that moved a bar would have split the headline count
  from the tiles beneath it. `target_level()` and `at_bar()` now answer for
  everyone, the MCP server included.
- `engine/outcomes.py` — the five gate outcome states and the evidence-grade
  rules, derived rather than stored, so a state cannot drift from the level that
  produced it. It is what keeps "could not assess" from rendering as "failed",
  and what stops a level being awarded above the grade of the evidence behind
  it.
- `engine/reference/` + `engine/refdata.py` — the dated reference data the
  instrument reasons against: gate states, autonomy classes, evidence grades,
  wording rules, sweep vocabulary. Every file carries `as_of`, `source_refs` and
  a `verification` status and the loader refuses one that does not, because
  reference data with no date on it is an assertion wearing a schema.
- `engine/gen_canvas_docs.py` — regenerates the canvas tables in the docs from
  `server/canvas.json`, so the prose describing the instrument cannot disagree
  with the instrument.
- `content-template/` — the per-engagement content pack. Copy it, rename it,
  fill it in; the engine imports it by module name off `sys.path`.
- `server/server.py` + `server/canvas.json` — an MCP server (stdio, Python,
  built on the official `mcp` SDK) with tools to record and retrieve scores
  in a fixed JSON shape, so two different runs (or two different people)
  produce directly comparable output.
- `server/test_server.py` — the scoring logic is plain functions over a JSON
  file, so it is tested without an MCP client:
  `uv run --with "mcp>=1.2.0,<2" python server/test_server.py`. The tests
  assert the properties the canvas states in words, which is the half that
  used to go unenforced.
- `.mcp.json` — wires the server up via `uv run --with mcp ...`, so the only
  prerequisite on the machine running Claude Code is `uv` (no manual
  `pip install` step).
- `commands/harness-eval.md` — the `/harness-eval` slash command: an explicit
  entry point that starts/resumes a run and walks the scoring workflow,
  instead of relying on Claude to infer intent from a natural-language ask.

## First use after installing or updating

Claude Code attaches MCP servers only at session start. Right after you
run `/plugin install` or `/plugin marketplace update`, the
`agentic-harness-eval` server is not attached yet in your *current*
session — restart Claude Code (or run `/mcp` to check/reconnect), then
run `/harness-eval`. The command itself checks for this and will tell you
plainly if it hits an unattached server, instead of failing with a
confusing "no solution name" symptom.

## Commands

| Command | Purpose |
|---|---|
| `/harness-eval [solution name] [version]` | Explicit entry point. Starts a new run (or resumes an existing one for the same solution/version via `list_runs`), pulls the canvas via `list_canvas`, then walks the scoring workflow: gates first, then the remaining dimensions, findings for every gap, `get_evaluation` for the scorecard and suggested verdict, `export_markdown` for the report. |
| `/health-check-artefacts [run record or solution]` | The step after scoring. Builds the Word report and the single-file HTML scroll story from a finished run record, via `engine/build_all.py`, and refuses to ship if the consistency gate fails. Scores nothing. |

The two are deliberately separate skills rather than one. Scoring runs over
many sessions against the solution and writes the run record through the MCP
tools; artefact building runs once at the end, reads that record, and touches
Python and the filesystem instead. Keeping them apart means a scoring turn
doesn't carry the build mechanics it can't use yet, and you can rebuild the
deck repeatedly against an unchanged run record without dragging the canvas
along.

Prefer `/harness-eval` over the natural-language ask below — it's the
discoverable, explicit way in and follows the workflow in a fixed order.

## MCP tools

| Tool | Purpose |
|---|---|
| `list_canvas` | Returns the full canvas: 23 dimensions (with per-level L1-L5 text, evidence-to-request, standards crosswalk), 4 clusters, ladder, gate flags, verdict/severity/complexity/status definitions, governance metrics, method, glossary. |
| `start_run(run_id, app_name)` | Opens an evaluation run for one app/version. |
| `record_score(run_id, dimension_id, level, confidence, evidence, note, recommendation, assessment_mode)` | Records/updates one dimension's score. `confidence` is `Confirmed` / `Plausible` / `Not assessed`. `assessment_mode` is `Assessed` / `Advisory` / `Not assessed`; the last two take no `level` and the tool refuses one, because a level against a dimension nobody examined enters the cluster average and the verdict as though it had been observed. |
| `record_finding(run_id, dimension_id, title, severity, complexity, description, note, recommendation, status, owner, review_date, evidence_of_closure, finding_id)` | Records/updates one finding (the Description/Note/Recommendation register underneath a dimension). `severity`: Critical/High/Medium/Low. `status`: Open/Closed/Won't Fix/Accepted Risk — Closed requires evidence, Accepted Risk requires an owner + review date. |
| `list_findings(run_id, dimension_id?, status?)` | Lists findings for a run, optionally filtered. |
| `get_evaluation(run_id)` | Full structured result: every score, cluster averages, gate scorecard, findings summary, advisory suggested verdict. |
| `export_markdown(run_id)` | Renders the run (scores + findings register) as a Markdown report and writes it to disk. |
| `list_runs` | Lists runs recorded so far. |

## Try it locally

```bash
claude --plugin-dir ./plugins/agentic-harness-eval
```

Then, inside Claude Code:

```
/harness-eval MyApp v2.3
```

Or, without the slash command, just ask Claude to "assess this agentic app's
maturity" — the `evaluate-agentic-maturity` skill triggers on that phrasing
too. `/harness-eval` is the explicit, discoverable way in; the skill is the
fallback for a natural-language ask.

## Data

Each run is one JSON file under the plugin's persistent data directory
(`${CLAUDE_PLUGIN_DATA}/runs/<run_id>.json`), so scores survive plugin
updates. Nothing here is specific to any one client or engagement — the
canvas in `server/canvas.json` is the general PhoenixDX methodology.

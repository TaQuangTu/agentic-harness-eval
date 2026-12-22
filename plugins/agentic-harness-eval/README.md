# Agentic Harness Evaluation

A Claude Code plugin that does two things to an agentic system, using one
instrument:

- **Designs one before it exists** — `/design-my-pipeline` walks you through the
  design and hands you a build brief a fresh Claude Code session can build from,
  plus a visual walkthrough of what you just decided.
- **Scores one that does** — `/harness-eval` assesses it against 23 dimensions,
  4 clusters, a 5-level ladder and 8 go-live gates, and
  `/health-check-artefacts` turns the run record into a Word report and a
  single-file HTML deck.

Those are the same canvas read in two tenses. The bar a design is written
against and the bar the built system is scored against are computed by one
function over one file, so **the gap between what was intended and what was
delivered is measurable rather than arguable.**

> The repository this plugin ships from carries the full explanation of the
> method — the ladder, the clusters, the gates, the five verdict forms and why
> cluster scores are never averaged into one number. This page is about the
> plugin: what it installs, what it runs, and what comes out.

---

## First use after installing or updating

Claude Code attaches MCP servers **only at session start**. Right after
`/plugin install` or `/plugin marketplace update`, the `agentic-harness-eval`
server is not attached in your *current* session — restart Claude Code (or run
`/mcp` to check), then run the command. Every command checks for this and says
so plainly rather than failing with a confusing symptom.

The only prerequisite on the machine is **`uv`**. `.mcp.json` starts the server
with `uv run --with mcp`, so there is no `pip install` step and no interpreter
to name.

---

## Commands

| Command | Purpose |
|---|---|
| `/design-my-pipeline [what you want to build]` | Design an agentic pipeline, skill or harness before it exists. Establishes the autonomy profile, which sets the bar on all 8 gates and produces an emphasis map deciding which dimensions get real questions. Walks the sections, records what was decided and — separately — what was deliberately left open. Writes `PIPELINE-SPEC.md` and `PIPELINE.html`. |
| `/harness-eval [solution name] [version]` | Score a system that exists. Starts a run, or resumes one for the same solution and version via `list_runs`, pulls the canvas via `list_canvas` rather than scoring from memory of it, then works the gates first and the remaining dimensions after, recording a finding for every gap. Ends with the gate scorecard, cluster averages reported separately, and a suggested verdict. |
| `/health-check-artefacts [run record or solution]` | The step after scoring. Builds the Word report and the single-file HTML scroll story from a finished run record via `engine/build_all.py`, and refuses to ship if the consistency gate fails. Scores nothing. |

### Three skills, not one

| Skill | When it runs |
|---|---|
| `design-agentic-pipeline` | Asked to design, architect, scaffold or plan an agent, pipeline, skill or harness |
| `evaluate-agentic-maturity` | Asked to assess, score or review one that already exists |
| `produce-health-check-artefacts` | After scoring stops — building the deliverables from the run record |

They are deliberately separate. Design runs before the system exists and the
assessment after; scoring spans many sessions and writes through the MCP tools,
while artefact building runs once at the end, reads that record, and touches
Python and the filesystem instead. Kept apart, a scoring turn does not carry
build mechanics it cannot use yet, and the deck can be rebuilt repeatedly
against an unchanged run record without dragging the canvas along.

---

## What comes out

| File | From | What it is |
|---|---|---|
| `PIPELINE-SPEC.md` | `/design-my-pipeline` | The build brief. Written for a **fresh Claude session that did not see the conversation** — it cannot ask a follow-up and will quietly invent anything the page leaves out, which decides the whole format. Its **Start here** section carries the literal first message to paste into that session. |
| `PIPELINE.html` | `/design-my-pipeline` | The same record drawn, for the person who has to understand and defend the design: the autonomy ladder with the marker on it, the blast-radius grid, the capability switches, the gates, the acceptance criteria by cluster. One self-contained file, no network. |
| `<solution>.docx` | `/health-check-artefacts` | The report: verdict, 23-dimension scoreboard, findings register by cluster, action plan, and a self-assessment appendix so the client can re-score between engagements. |
| `<solution>.html` | `/health-check-artefacts` | The scroll story: one file, zero third-party imports, no CDN, no web fonts, every asset embedded. Opens from `file://` with no network, because a client's security team should not have to whitelist anything to read a report. |

Both HTML files are generated, never hand-written, and never pasted into the
chat — each is on the order of 200 KB, and generating them on disk is precisely
how they stay out of the context window.

---

## MCP tools

16 tools over two stores: nine for assessment, seven for design.

### Assessment

| Tool | Purpose |
|---|---|
| `list_canvas` | The full canvas: 23 dimensions with per-level L1–L5 text, evidence-to-request and standards crosswalk, 4 clusters, the ladder, gate flags, verdict/severity/complexity/status definitions, governance metrics, method, glossary. |
| `start_run` | Opens an evaluation run for one solution and version. |
| `set_engagement_profile` | Autonomy class declared and observed, agency scope, consequence tier, access tier, probe authority, relationship and residency. It sets the bar on every gate, so scores are refused until it exists — a level recorded against no bar cannot be compared to anything. |
| `record_score` | One dimension's level, confidence, evidence, note and recommendation. `assessment_mode` is `Assessed` / `Advisory` / `Not assessed`; the last two take no level and the tool refuses one, because a level against a dimension nobody examined would enter the cluster average and the verdict as though it had been observed. |
| `record_finding` | One finding under a dimension: severity, complexity, description, note, recommendation, status. `Closed` requires evidence of closure; `Accepted Risk` requires a named owner and a review date. |
| `list_findings` | Findings for a run, optionally filtered by dimension or status. |
| `get_evaluation` | The full structured result: every score, cluster averages, gate scorecard, findings summary, advisory suggested verdict. |
| `export_markdown` | Renders the run — scores plus findings register — as a Markdown report. |
| `list_runs` | Runs recorded so far. |

### Design

| Tool | Purpose |
|---|---|
| `start_design` | Creates or resumes a design. |
| `set_design_profile` | Autonomy class, agency scope, consequence tier, and whether it uses tools, delegates to other agents, handles personal data, retrieves from a knowledge base, or has volume or unit cost that changes the design. Step 0: it sets the bar on all 8 gates and returns the emphasis map that decides how deep each dimension is worth going. |
| `record_design_decision` | One section of the spec, as Markdown prose. Sections 3 and 13 are derived from the profile and the canvas and are refused here. |
| `record_open_decision` | Something raised and deliberately left open. An open decision carrying the user's name is worth more than a sensible default carrying ours, and this is the easiest thing in a long guided session to lose. |
| `get_design` | Profile, computed bar, per-dimension emphasis with reasons, sections captured, required sections still missing, dimensions with unconfirmed applicability. |
| `export_spec` | Renders `PIPELINE-SPEC.md`, and returns the design record's path so `engine/gen_pipeline.py` can build `PIPELINE.html` from the same record. |
| `list_designs` | Designs recorded so far. |

---

## What's inside

### The instrument

- `server/canvas.json` — the canvas itself. 23 dimensions, 115 level
  definitions, the gates, the verdict forms. The single source of every number.
- `server/server.py` — the MCP server (stdio, Python, built on the official
  `mcp` SDK). Scores and designs are recorded in a fixed JSON shape, so two
  runs — or two people — produce directly comparable output.
- `server/test_server.py` — the logic is plain functions over a JSON file, so it
  is tested without an MCP client. The tests assert the properties the canvas
  states in words, which is the half that used to go unenforced.
- `.mcp.json` — wires the server up and points both stores at
  `${CLAUDE_PLUGIN_DATA}`, so a plugin update cannot delete them.

### The engine

- `engine/build_all.py` — the entry point for the assessment artefacts. Enforces
  the order: report markdown → Word → deck HTML → verify.
- `engine/verify.py` — the consistency gate. Fails the build rather than
  shipping a stale number.
- `engine/canvas.py` — the canvas as the engine sees it, and the only place that
  answers *what level does this dimension have to reach*. The bar used to be
  defined three times over and agreed only because every gate happens to target
  L4 today, so the first profile that moved one would have split the headline
  count from the tiles beneath it.
- `engine/outcomes.py` — the five gate outcome states and the evidence-grade
  rules, derived rather than stored. It is what keeps *could not assess* from
  rendering as *failed*, and what stops a level being awarded above the grade of
  the evidence behind it.
- `engine/designspec.py` — the canvas in the future tense: the emphasis map, the
  derived acceptance criteria, and `_as_run()`, which lets `canvas.target_level`
  read a design. One function computes both ends' bar.
- `engine/gen_spec.py` — renders `PIPELINE-SPEC.md`.
- `engine/gen_pipeline.py` — renders `PIPELINE.html` from the same design
  record. Nothing in it is a second source of truth; the prose is quoted rather
  than summarised, and an unfilled required section is drawn as a hole with a
  red dashed border rather than left blank.
- `engine/gen_report.py`, `engine/build_docx.py` — the assessment report.
- `engine/gen_deck.py`, `engine/diagrams.py` — the assessment deck.
- `engine/deck_shell.py` — the scroll-story shell both decks share: the fixed
  header, the frame rail, the command palette, the reveal. It is shared because
  `deck_theme.JS` reads a precise set of ids and attributes, and a page that
  spells one of them differently loses a feature *silently* — written twice, the
  second copy is the one that rots.
- `engine/deck_theme.py` — the stylesheet and the interaction layer, once.
- `engine/deck_audit.py` — the visual review step. Every one of `verify.py`'s
  checks is about a number, and none can see a label sliced off at the edge of a
  tile, so the audit ships *inside* the deck and runs in a browser at a width.
  Open the built deck with `?audit=stress` and it swaps in the longest labels
  the canvas can produce before measuring — the only run that catches the class
  of defect that made all eight gate tiles cut the dimension name in half under
  real content while the build reported `0 failed`.
- `engine/contract.py` — what the engine requires of a content pack, read out of
  the engine's own AST rather than written down, so adding a read adds a
  requirement. It reports every missing name at once instead of one
  `AttributeError` per build.
- `engine/reference/` + `engine/refdata.py` — the dated reference data the
  instrument reasons against: gate states, autonomy classes, evidence grades,
  wording rules, sweep vocabulary. Every file carries `as_of`, `source_refs` and
  a `verification` status, and the loader refuses one that does not — reference
  data with no date on it is an assertion wearing a schema.
- `engine/gen_canvas_docs.py` — regenerates the canvas tables in the docs from
  `server/canvas.json`, so the prose describing the instrument cannot disagree
  with the instrument.
- `engine/config.py` — resolves the content pack and output paths.
- `content-template/` — the per-engagement content pack. Copy it, rename it,
  fill it in; the engine imports it by module name off `sys.path`.

---

## Data

Each run is one JSON file under `${CLAUDE_PLUGIN_DATA}/runs/`, each design one
under `${CLAUDE_PLUGIN_DATA}/designs/`, so both survive plugin updates. Nothing
in this plugin is specific to any one client or engagement — the canvas in
`server/canvas.json` is the general, vendor-neutral methodology.

## Try it locally

From a checkout of the repository:

```bash
claude --plugin-dir ./plugins/agentic-harness-eval
```

Then, inside Claude Code:

```
/design-my-pipeline a refund agent for our billing team
/harness-eval MyApp v2.3
```

## The two rules the whole design exists to protect

**A number exists in exactly one place.** Every count, bar and threshold is read
from `server/canvas.json` or computed from it. A second copy is the one that
drifts, and it drifts silently.

**When the gate fails, fix the cause — never the check.** `engine/verify.py`
exits non-zero on any failure. Loosening a check to get a clean build is the one
failure mode this instrument exists to prevent, and it is the easiest thing in
the world to do by accident.

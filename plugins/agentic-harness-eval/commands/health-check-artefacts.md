---
description: Build the two PhoenixDX health check deliverables — the Word report and the single-file HTML scroll story — from a completed maturity run
argument-hint: "[run record path or solution name]"
---

Build the health check artefacts for: $ARGUMENTS

Use the `produce-health-check-artefacts` skill. Read it before you start — the
method section in it is not background reading, it is the part that decides
whether the deliverable is honest.

This command does **not** score anything. Scoring is `/harness-eval` and the
`evaluate-agentic-maturity` skill. This one starts from a finished run record.

## 0. Find the run record before doing anything else

The run record is the single source of truth for both artefacts. Locate it in
this order:

1. the path given in the arguments, if it is a path;
2. `runs/*.json` next to the content pack in the working directory;
3. the `agentic-harness-eval` plugin's data dir, if that plugin is installed
   and its MCP tools are reachable — `list_runs` then export.

If you cannot find one, stop and say so plainly: "No completed run record
found — this command builds artefacts from a scored run, it does not score.
Run `/harness-eval` first, or point me at the run JSON." Do **not** start
writing prose from the conversation, and do not reconstruct scores from
memory. An artefact assembled from recollection defeats the entire design.

Then sanity-check what you found and report it back in one line before
building: number of dimensions scored, number of findings, number of gates at
target, and whether any dimension is Not assessed. If dimensions are missing,
say which — a partial run produces a partial report and the reader must be
told which.

## 1. Confirm the content pack exists

Beside the run record there must be a `content/` directory. If there is only
`content-template/`, copy it to `content/` and tell the user which files they
now need to fill (`brand.py`, `narrative.md`, `candid.py`, `actions.py`,
`registers.py`, `diagram_data.py`). Do not invent client branding, a narrative
voice, or a register entry.

`content/actions.py` needs one imperative line per finding. The build fails on
a gap, deliberately — so if coverage is short, list the missing finding ids
rather than padding them with filler.

## 2. Before you believe the finding list, run the vocabulary sweep

Only if the run was scored in this same body of work and the sweep has not
already been run. Take every concept the canvas names, search all modules for
each term, and account for **every** hit rather than every interesting one.

On the reference engagement this returned twelve subsystems nobody had read,
after the report was otherwise complete — including one that the report had
explicitly and wrongly said did not exist. It takes under an hour. Findings it
produces go into the run record before the build, not into the prose after it.

Same test on the document pack you were given: open every file, including the
ones that look like commercial paperwork. One unopened workbook reframed half
of the reference report.

## 3. Build

```
uv run --with python-docx python engine/build_all.py \
    --content content/ --run runs/<run-id>.json --out out/
```

The entry point enforces the order — report markdown, docx, deck html, verify.
Do not run the stages by hand to skip one.

`python-docx` is the only third-party dependency. The HTML deck needs nothing
beyond the standard library, but `build_all` imports the docx stage at module
level, so run it with `--with` rather than bare `python` or the deck will not
build either.

## 4. The gate decides, not your reading of the output

`engine/verify.py` exits non-zero on any failure. When it fails:

- **Fix the cause, never the check.** If the gate says an `F-n` citation does
  not resolve, the citation or the traceability column is wrong — that is the
  gate doing its job. On the reference engagement this caught a real defect
  that reading had missed: every `F-n` reference in the Word document was
  unresolvable on paper because the findings table carried no `F-n` column.
- If a check is genuinely wrong, say so explicitly to the user and explain
  why before changing it. Silently loosening the gate is the one failure mode
  this whole design exists to prevent.

Add a new check the first time a class of error gets past you.

## 5. Report back

Give the user, tersely:

- the two output paths;
- the verdict and the gate count (`n of 8 at L4`);
- severity totals and finding count, from the run record not from the prose;
- what the gate checked and passed;
- anything the assessment could not see, stated as "could not confirm", never
  softened into "confirmed safe".

Then offer the tech-lead ask list as a separate file if the engagement has open
dependencies — the client's technical lead needs plain English and a ranked
list, not a register. Put the cheap-and-high-swing asks first: the ones where a
one-sentence answer decides whether a finding is Critical or nothing.

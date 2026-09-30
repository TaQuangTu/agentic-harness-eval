# Content pack

Copy this directory, rename it for the engagement, and fill it in. The engine
never changes.

```
cp -r content-template content-<engagement>
uv run --with python-docx python engine/build_all.py \
    --content content-<engagement> --run runs/<engagement>.json --out out
```

The engine finds the pack from `--content`, or from the `CONTENT_DIR`
environment variable, or `./content` if neither is given. Same pattern for
`--out` / `OUT_DIR` / `./out` and `--run` / `RUN_FILE` /
`<content>/run.json`. The pack is put on `sys.path`, so these files are plain
modules the engine imports by name — there is no plugin registry to update.

## What feeds what

| File | Report (`.md` / `.docx`) | Deck (`.html`) |
| --- | --- | --- |
| `narrative.md` | every chapter; the `{{MARKER}}`s are filled from the run record | — |
| `actions.py` | the Action and Owner columns of both action tables | the action slides |
| `registers.py` | the assumptions, dependencies and corrections tables, and the `N_*` counts that describe them | the three register frames |
| `candid.py` | the *Candid Analysis* chapter | the two "said plainly" frames |
| `brand.py` | output file names, the Word template, the `<vendor> Recommendation` heading | title slide, footer, the whole palette |
| `deck_text.py` | — | verdict, executive summary, cluster notes, limitations, method, radar notes, register commentary, second assessment |
| `diagram_data.py` | — | the pipeline diagram and the sequence diagram |
| `sweep.py` | the optional *What a second search found* section | the optional sweep frame |
| the run record (`.json`, outside the pack) | every finding, level, table and count | the same, via `engine/gen_report.py` |

Nothing else is engagement-specific. If you find yourself wanting to edit
`engine/`, the value probably belongs in `brand.py` or `deck_text.py`.

## The run record that ships with this pack

`run.json` here is a **smoke run**, not an engagement. Every string in it is the
literal word `PLACEHOLDER`, so an unreplaced one reads as an unfilled field and
never as a judgement somebody made. It exists because a pack that cannot build
is a pack that silently rots — the same reason `engine/contract.py` exists.

Regenerate it rather than editing it:

```
uv run --with "mcp>=1.2.0,<2" python server/make_template_run.py
```

It is written through the server's own `_record_score` and `_record_finding`, so
the smoke record's shape is wrong only if the server is. Its levels and grades
are chosen to exercise every gate outcome state — at the bar, below it on
observed evidence, below it on documentation only — rather than to look healthy.
A smoke run where everything passes tests the happy path, and the happy path is
not where this instrument breaks.

## Fill order

0. **Delete the smoke run.** `run.json` here and the `PLACEHOLDER` entries in
   `actions.py` exist so a clean checkout builds. They are a pair; delete them
   together.
1. **`brand.py`** — five minutes, and the build will not run without it.
2. **The run record** — findings, dimension scores, clusters. Everything
   downstream counts from this.
3. **`actions.py`** — one line per finding. The build fails naming any finding
   without one, so this is not optional.
4. **`narrative.md`** — the long one.
5. **`registers.py`** — as the assumptions and dependencies become clear.
6. **`candid.py`**, **`deck_text.py`** — the authored judgement.
7. **`diagram_data.py`**, **`sweep.py`** — optional. Empty a list and the
   engine drops the frame that draws it rather than rendering a stub.

## The rules the engine enforces

- Every finding needs an `ACTION`. `SystemExit` at import, naming the finding.
- Every `{{MARKER}}` must resolve. `SystemExit` from `gen_report`, and
  `verify.py` checks both artefacts again afterwards.
- Every `F-n`, `A-n` and `D-n` cited anywhere must be a real row.
- `candid.DECK_FRAMES` must lay out every block in `BLOCKS` exactly once.
- Severity totals must agree between the run record, the report and the deck.
- `deck_text.VERDICT` must appear exactly once in the deck.

Run `python engine/verify.py --content ... --run ... --out ...` on its own
after any hand edit to an output file. It prints one PASS or FAIL per check and
exits non-zero if anything failed.

## Two things not to write here

- **A number the run record can compute.** Use a `{{MARKER}}`, or a printf
  placeholder in `deck_text.py`. This is what stops the prose contradicting the
  tables.
- **A claim with no finding behind it.** `candid.py` and `deck_text.py` add
  tone and judgement to findings that already exist. They do not introduce new
  assertions, because nothing downstream can audit one.

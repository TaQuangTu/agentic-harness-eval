# engine/reference

Dated facts about the world, held as data rather than as constants.

The field this instrument assesses changes monthly. A threshold written into a
function is a fact nobody can date, and a consultancy whose instrument quietly
cites last year's law is in a worse position than one that cites none. So every
file here carries three fields, and [`../refdata.py`](../refdata.py) refuses to
return one that does not:

| Field | Meaning |
|---|---|
| `as_of` | The date the contents were last checked against the source |
| `source_refs` | Where the contents came from |
| `verification` | `verified` \| `secondary` \| `unverified` — how hard that check was |

`verification` exists because "we read the primary source" and "a vendor blog
said so" are different claims, and the difference should survive into the
report. `unverified` is allowed. Pretending is not.

## The files

| File | What it fixes | `verification` |
|---|---|---|
| [`evidence_grades.json`](evidence_grades.json) | A level records how good a solution is; a grade records how well we know it. The canvas had the first and not the second | `verified` |
| [`gate_states.json`](gate_states.json) | A gate had two states, so a gate nobody could assess printed as a gate that had been assessed and failed | `verified` |
| [`autonomy_classes.json`](autonomy_classes.json) | One bar for every solution. A retrieval assistant and an agent that moves money were held to the same L4 | `verified` |
| [`wording.json`](wording.json) | The overclaim happens in the renderer, not the assessor | `verified` |
| [`sweep_terms.json`](sweep_terms.json) | The vocabulary an assessor greps for before reading anything | `verified` |
| [`framework_defaults.json`](framework_defaults.json) | What you get if you change nothing. Read from documentation, not tested | `secondary` |
| [`lifecycle.json`](lifecycle.json) | The model-pinning and retirement rule. Deliberately holds no dates yet | `unverified` |

Not populated on this branch: the regulatory packs, the threat taxonomies and
the crosswalks. Those need an owner named first (HD-12), because reference data
with no owner starts failing its own staleness check within a year.

## Staleness

`refdata.stale(report_date)` reports any file past its window: 365 days, or 183
for the platform files (`framework_defaults`, `lifecycle`), which move faster
than standards do. It is passed the run's `report_date` and never the build
machine's clock, so re-rendering last quarter's assessment does not start
reporting this quarter's staleness.

## Two deliberate deviations from the brief

**JSON, not YAML.** The brief specifies YAML. The engine builds with nothing
installed but `python-docx`, and the deck renderer is pure standard library.
Adding a parser dependency to read files the engine reads on every build would
cost that property for a syntax preference.

**No fabricated dates.** `lifecycle.json` carries the rule and an empty
`retirements` list rather than a transcribed schedule. A list of retirement
dates copied once and never owned is worse than no list, because it reads as
though somebody checked.

## The content boundary

Nothing here may name a client, a solution or an engagement. This is
engine-level and client-agnostic; anything engagement-specific belongs in the
content pack or the run record.

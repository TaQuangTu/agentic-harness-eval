# v-next changelog

One entry per work package, as the brief's Section 19 requires. A work package
is only listed once its acceptance criteria are met and `verify.py` passes.

## WP0 -- Gap map

The brief's proposals mapped against the real canvas. `current-canvas.md`
generated from `server/canvas.json`; `gap-map.md` and
`criteria-classification.md` written against it; `decisions.md` opened with all
twelve human decisions recorded as open.

Two things changed in the engine as a side effect, both of them fixes:

- `engine/canvas.py` -- the engine now **reads** the canvas instead of
  remembering it. The number of gates, the bar, the ladder and the five verdict
  forms were previously literals spread across three renderers and the README.
- One definition of "at the bar". `gen_report` counted a gate as met at
  `level >= 4`; `gen_deck` used `level >= target_level`. Both now call
  `canvas.at_bar`.

## WP2 (partial) -- Reference data set

`engine/reference/` as a versioned, client-agnostic set. Every file carries
`as_of`, `source_refs` and `verification`, and a loader refuses any file that
does not. Populated on this branch: evidence grades, gate outcome states,
autonomy classes, wording rules, sweep terms, framework defaults, lifecycle.

Not populated: the regulatory packs, the threat taxonomies and the crosswalks.
Those need the quarterly-update owner named first (HD-12), because reference
data with no owner starts failing its own staleness check within a year.

## WP1 (partial) -- Run record, additively

The engagement profile, evidence grades and gate outcome states are recorded on
runs that have them and absent on runs that do not. Every v1 run record still
builds. No schema file yet; the fields are validated by the consistency gate.

## WP11 (partial) -- Consistency gate

The checks from Section 18.1 that read only the run record and the reference
data. The ones that need the canvas rewritten, the registers built or the
automated checks running are not implemented and are not counted.

Six checks landed, `VC-G1` to `VC-G6`:

| | What it catches |
| --- | --- |
| `VC-G1` | the five gate states not totalling to the headline count -- the number quoted back at us in a steering meeting |
| `VC-G2` | `EG-5`. A gate called a confirmed failure on evidence nobody observed |
| `VC-G3` | `EG-1`--`EG-3`. A level recorded above the grade of evidence under it, in a run record hand-edited after the server wrote it |
| `VC-G4` | a scored gate with no evidence grade at all -- an unasked question, reported rather than assumed away |
| `VC-G5` | the wording rule: prohibited language in the note, recommendation or finding title of a gate that was not demonstrated |
| `VC-G6` | the artefacts not distinguishing a failed gate from an unproven one |
| `VC-G7` | a waiver still standing after the engagement fact it rested on changed |

`VC-G5` reads the assessor's own voice and not the subject's. `evidence` and a
finding's `description` are where the subject's strings land -- an error message
reading "auth failed", a control named `vulnerability-scan` -- and a rule that
cannot tell a quotation from a claim gets switched off within a week.

Two more on the repo's own documents, taking `verify.py` from 93 to 101:

- **The generated canvas extract is now actually checked.** `docs/vnext/README.md`
  said `verify.py` regenerates `current-canvas.md` and fails when the committed
  copy differs. It did not: `gen_canvas_docs.py` grew a `--check` mode that
  nothing called. A 367-line hand-checkable copy of 115 level definitions is the
  second source of truth the repo's first rule exists to stop.
- **Every relative markdown link resolves.** Found by hand:
  `docs/vnext/README.md` linked `criteria-classification.md`, which was never
  written. The new check immediately found a second copy of the same broken link
  in `gap-map.md`. A repo whose selling point is that it cannot contradict
  itself should not ship a table of contents pointing at a file that is not
  there.

## WP16 (partial) -- Wording

`engine/reference/wording.json` is now enforced rather than documented.
`outcomes.requires_hedged_wording` reads which states the rule binds off the
reference data, so the rule and the set it applies to cannot be edited apart.
`NA` deliberately carries no wording rule: "this gate does not apply" is a claim
about scope and is fully defensible.

The marker `N_GATES_AT_L4` is now `N_GATES_AT_BAR`, and the deck's three
hard-coded "L4"s read `canvas.bar_label(run)`. A profile that holds an
observing system to L3 would otherwise have produced a deck whose tiles said
`AT L3` under a headline that said `gates at L4`.

And two more found by a defect in this branch's own work, taking it to 103. A
bad edit to `gen_deck.py` shipped the literal `" + BAR_LABEL + "` into the
deck's gate section, and all 101 checks passed with it present -- no check read
that sentence. `verify.py` now reads every sentence of both artefacts for
renderer source that leaked into the prose instead of being run. The existing
check for unresolved `{{MARKER}}`s covered the content pack's placeholders; this
covers ours.

## WP11 (cont.) -- A waiver that can go stale

`NA` and `CNA` are the two claims that remove a dimension from the verdict,
which makes them the two most worth re-reading. Until now a `not_applicable_basis`
was free text tied to nothing: "sandboxing does not apply, the agent only reads"
outlived the sprint that gave the agent a shell, and nobody had to defend it
twice. A waiver that cannot go stale is a waiver nobody re-reads.

Borrowed, with attribution, from the baseline file in
[NVIDIA/SkillSpector](https://github.com/NVIDIA/SkillSpector) (Apache 2.0),
where a suppressed finding is fingerprinted over what it was suppressed *for*
and re-activates when any of that changes. See HD-13: the scanner itself is not
adopted and its score is explicitly kept out of our ladder, but this piece of its
design is better than what we had.

The two waivers bind to different facts, because they are different claims:

| | Bound to | Falsified by |
| --- | --- | --- |
| `NA` -- does not apply | what the system *is*: observed autonomy class, agency scope, consequence tier | the thing turning out to do more than the waiver assumed |
| `CNA` -- could not assess | what we were *given*: access tier, probe authority | access arriving later in the engagement |

Binding both to the whole profile would fire on every unrelated edit, and a
check that cries wolf is one somebody switches off -- which costs more than the
rule earns. `reference_data_version` is recorded for provenance and deliberately
kept **out** of the fingerprint: a quarterly taxonomy refresh does not falsify a
claim about what a system does, and expiring every waiver on a data bump would
train people to re-stamp them unread, which is worse than not checking because it
looks like review.

Two enforcement points, because one is not enough:

- **At write time**, `record_score` refuses a waiver before the engagement
  profile exists. A waiver that never had a binding can never be shown to have
  gone stale, so the unbound case is stopped rather than reported.
- **At build time**, `VC-G7` re-derives the fingerprint from the *current*
  profile and fails the build naming what changed. This is the path the write-time
  refusal cannot cover: a record hand-edited afterwards, or one written before the
  rule existed.

`recorded_waiver` is deliberately not `gate_state`. A dimension marked Advisory
carries no level and so *reads* as CNA, but nobody claimed anything -- there is
no reason code to bind and nothing to go stale. Holding those to the rule would
fire the check on scores it cannot apply to.

`verify.py` 103 -> 104. Nine tests cover it, including the end-to-end case the
mechanism exists for and the quiet cases that keep it switched on.

**Migration.** A run record carrying a waiver written before this change has no
binding and `VC-G7` will name it. That is the intended behaviour and not a
regression: an unbound waiver cannot be shown to be current, and treating it as
fine because it predates the rule would quietly keep every one of them. Re-record
it against the profile.

## Two defects found by building the template

Neither was in scope; both were found by making `content-template` build from a
clean checkout, which is why that was worth doing.

- **The template had no run record.** `engine/config.py` exits without one and
  `runs/` is gitignored, so the pack the repo ships was the one pack nobody
  could build. `server/make_template_run.py` now generates it through the
  server's own functions -- not as a committed blob, which would be a second
  definition of the run record's shape and would drift silently. The levels and
  grades are chosen to exercise every gate state rather than to look healthy.
- **A run with no findings crashed the build.** `max()` over an empty
  discipline count in `gen_deck.s_impact`. The instrument took itself down on
  exactly the outcome it most needs to be able to report: we looked and found
  nothing.

## Two ladder descriptors that scored an operating-model choice as a defect

Recorded in the gap map as Canvas v2 work, fixed here instead, because the
distribution that goes to clients carries `canvas.json` and not the gap map —
so "we know about it" would have travelled only with the copy that did not need
the warning. Fixing the cause rather than annotating around it is the repo's own
rule.

| | Was | Now |
|---|---|---|
| **D10** Human-Agent Interaction | L3 "Human reviews in the loop", L4 "Human on the loop" | The rungs name no shape. L3 asks whether the supervision shape is a recorded decision **matching the autonomy class**; L4 asks whether it **holds under load** |
| **D11** Workflow & Process | L4 "always running with priorities set by the human" | "the run trigger — on demand, scheduled or continuous — is a **deliberate choice** with the queue's priorities set by the human" |

D10 was the one with teeth. On-the-loop is the *weaker* involvement, so a
solution with a legally required human decision maker scored as less mature than
the thing that requirement exists to prevent — the instrument marking compliance
down. The autonomy class already scales the bar by `A1`–`A4`; the descriptor was
the part that had not caught up. Two `below_at_bar` anchors were added so an
assessor has the concrete test, including the statement that a required human
decision maker is evidence of control and never immaturity.

Neither dimension is a gate, so no verdict changes. Levels already recorded
against the old text remain valid: both rungs ask for strictly more than before,
not something different.

## Housekeeping

`plugin.json` declared `"license": "MIT"` with no LICENSE file in a repo whose
README says "PhoenixDX proprietary methodology". It also carried the author
"PhoenixDX Audit Team" and the keyword "audit", both of which the artefacts
skill explicitly forbids in client-facing language. Corrected. The same
"PhoenixDX Audit Team" string survived in `.claude-plugin/marketplace.json`,
missed because that file sits at the repo root rather than in the plugin.
Corrected there too.

---

# The design half — `/design-my-pipeline`

The health check scores something that exists. By the time it can, the decisions
that set a solution's ceiling — what it is allowed to do, where the human sits,
what an agent may touch — have already been made, usually without anyone naming
them. The assessment can only report the consequence.

`/design-my-pipeline` runs the same canvas forward and exports
`PIPELINE-SPEC.md`, a self-contained build brief handed to a **fresh** Claude
Code session. Fresh is the constraint the whole thing is designed against: that
reader cannot ask a follow-up, will build exactly what the page says, and will
quietly invent anything it leaves out.

## Why it cannot disagree with the assessment

The bar in the spec and the bar in the assessment are the same
`canvas.target_level` call. Section 3 is the profile rendered; section 13 is the
level definitions at that bar. `record_design_decision` refuses both — a
hand-written section 13 would be a second copy of 115 level definitions, which
is the drift the repo's first rule exists to stop.

## Two failure modes it is built against

**A questionnaire.** A fixed list of forty questions asked of everyone means a
nightly reconciliation batch and a customer-facing refund agent get the same
questions, most irrelevant to each, and people start answering to get through
it. So `designspec.emphasis()` derives per-dimension depth from the profile:
`deep` gets real questions, `light` gets one, `confirm` means ask once whether
the dimension applies at all. All 23 are always accounted for — never a subset.

**A complete-looking document half of which is our suggestions.** `REQUIRED`
sections, a warning banner naming each gap, in-place `NOT CAPTURED` markers,
`export_spec` reporting `complete: false`, and an empty body refused rather than
stored. Anything the user did not decide becomes an open decision carrying their
name, not a default carrying ours.

## Found while rendering real output

`_DEEPEN` keyed d10 on `autonomy`; the profile stores `autonomy_class_observed`.
The one dimension about human decision rights silently never deepened — a typo
in a key reads exactly like "this does not apply". It was invisible to the tests
because every assertion was about dimensions that *did* deepen. Now tested
against the profile's actual keys, for every fact in both maps.

## Three numbers about the repo, kept by hand in prose

The README advertised 8 MCP tools against a server defining 9: `set_engagement_profile`
was added and the table was not, and that table is the only place a tool's
purpose is written down. The pipeline SVG carried a hardcoded `67 consistency
checks` against a README saying 104. Both now derive. This is the third time
this class has gone stale — after the check count and the merged-skill line
count — so `verify.py` gates the tool table too.

## The two distributions

Both packs were assembled by hand once, and the result was the defect this repo
exists to resent: the gap map documenting two canvas defects shipped only
internally, while `canvas.json` carrying them shipped to clients.

`tools/make_packs.py` now builds both from `git ls-files` — not a filesystem
walk, because content packs, run records, built reports and design records are
gitignored precisely because they are client material. The client pack is a
**named subtraction**: every withheld file carries its reason, an exclusion that
matches nothing fails the build, and a link from a shared page into a withheld
file fails it too.

Measured on this build: six files withheld, and of the 64 shared paths exactly
two differ — the root README's install block and `docs/vnext/README.md`. Nothing
capability-bearing differs at all.

## The install, as a client actually experiences it

The first client to test the pack could not install it, and the repo had no way
of knowing. Two independent defects, neither visible from inside this
repository.

**The README invited a single paste.** The two install commands sat in one
fenced block. Pasted together into a session, `/plugin marketplace add` — given
no inline argument — opened its "Add Marketplace" dialog, which then read the
*second* line as the answer. The failure surfaced as a message about GitHub
owner/repo shorthand, which had nothing to do with anything the client had done
wrong. Install is now one terminal line with both arguments inline, so no
dialog can open, and the document says plainly not to run it inside a session.

**The MCP server could not start on Windows.** `.mcp.json` ran
`uv run --with mcp … python3 …`, and there is no `python3` on a Windows PATH.
The plugin installed, reported success, and exposed no tools. `uv` runs a `.py`
file without being told an interpreter name, so the name is simply gone.

That second one is the interesting failure. Every check in `verify.py` read
something; none of them *ran* anything, and the one command in this repo that is
handed to a different program on someone else's machine was the one nobody could
check by reading. So check 107 spawns the command out of `.mcp.json`, with
`${CLAUDE_PLUGIN_ROOT}` resolved, and requires an MCP `initialize` to come back.
Negative-tested against the shipped defect: restoring `python3` fails it.

Also: the pack build staged its trees beside the archives, and the client opened
Claude Code in the *staging copy* rather than unpacking the zip — which also
meant the build could not re-run while their session held the directory open.
Staging moved to a temp directory. Only the two zips land in the output folder.

Checked and rejected: shipping a `.claude/settings.json` carrying
`extraKnownMarketplaces` and `enabledPlugins`, which would have made the install
genuinely zero-command. Measured, in a trusted directory and in a fresh one, via
the CLI and via a real session: the marketplace is not registered and the plugin
does not load. `--plugin-dir` and a project-local `.claude/skills/` copy were
tested too and do neither. One command is the platform floor, so the honest
thing is one command that cannot go wrong rather than config that looks like it
works.

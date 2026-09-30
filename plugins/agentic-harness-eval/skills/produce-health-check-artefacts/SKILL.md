---
name: produce-health-check-artefacts
description: Turn a completed 23-dimension agentic maturity run into the two PhoenixDX deliverables — a Word report and a single-file HTML scroll story — from one source of truth, with a consistency gate that makes the two artefacts unable to disagree. Use after scoring is complete, or when asked to produce, rebuild, or refresh a health check report, deck, or presentation.
---

# Produce the health check artefacts

## Register first: this is not an audit

Say "health check", "review", "findings", "backlog". Not "audit", not
"auditor", not "non-compliance". We are not a Big Four assurance function and
adopting their register makes colleagues defensive for no gain. Keep the word
"audit" only where it is genuinely technical — audit columns, an audit trail,
or the client's own artefact names.

The reframe is not cosmetic, because the usual reader of this document is a
delivery team who **already succeeded**. A proof of concept that proved the
approach and won the next phase did its job. It was never scoped to answer
"is this safe in front of a customer", and most of what a health check raises
was out of scope, unfunded, or explicitly excluded in the contract. If the
document reads as a scorecard on the last phase, the team defends instead of
planning, and a backlog nobody adopts is worth nothing.

So: **state the purpose before the first number.** What the last phase was
for, that it met that, and that this is a starting backlog for the next one.
The engine puts `deck_text.PURPOSE` first on the orientation frame for exactly
this reason. Then keep the narrative light — plain, warm, specific. A finding
is a thing to do, not a charge sheet. Credit by name where credit is due, and
say plainly when the gap was never bought rather than dropped.

Scoring is a different skill (`evaluate-agentic-maturity`). This one starts
where that one stops: a run record exists, dimensions are scored, findings are
recorded. From here there are exactly **two deliverables**, and they are
generated, never written by hand.

| Deliverable | What it is | Who reads it |
|---|---|---|
| `<SOLUTION>_Agentic_Solution_Review_Report.docx` | The formal report. PhoenixDX template. Defensible, complete, dull on purpose. | The client's risk, compliance and exec functions. Gets filed. |
| `<SOLUTION>_Health_Check.html` | One file. A scroll story with hyperframes, generated SVG diagrams, a filterable findings register. No external assets, no build step, survives being emailed. | The people who have to act on it. Gets read. |

**Both come from the same run record.** That is the whole design. A number can
never be right in one and wrong in the other, because neither artefact contains
a number — they contain the code that reads one.

---

## Rule zero: nothing is written twice

Before adding any sentence to either artefact, find where it already lives.

- A finding's text lives in the run record. Both artefacts read it.
- A count lives in `registers.counts()` or is derived from the run record.
  Prose refers to it as `{{N_FINDINGS}}`, never as "73".
- The blunt-language chapter lives in `content/candid.py` and is consumed by
  **both** the Word report and the deck, so the formal version and the honest
  version cannot drift.
- The diagrams read the run record. Re-score a dimension and the radar redraws.

If you find yourself typing a number into prose, stop. Add a marker and a
substitution. The engine raises `SystemExit` on any unresolved `{{MARKER}}`,
which is deliberate: a build that would have shipped a stale number fails
instead.

---

## The build

```
uv run --with python-docx python engine/build_all.py \
    --content content/ --run runs/<run-id>.json --out out/
```

`python-docx` is the only third-party dependency and only the Word half needs
it. The deck is pure standard library and embeds every asset. But `build_all`
imports `build_docx` at module level, so without it nothing builds -- hence
`--with`, which matches how the MCP server already gets `mcp` and needs no
separate install step.

Order matters and the entry point enforces it:

1. **report markdown** — chapters assembled from the run record plus
   `content/narrative.md`
2. **docx** — the markdown rendered into the PhoenixDX template
3. **deck html** — imports the report generator, so the two share `SCORES`,
   `FINDINGS`, `CLUSTERS`, `DISPLAY` and `ACTION` rather than duplicating them
4. **verify** — the consistency gate, below

Never run step 3 without step 1. Never ship without step 4 passing.

---

## The consistency gate

`engine/verify.py`. Non-zero exit on any failure. It checks:

- no unresolved `{{MARKER}}` in either artefact
- every `F-n` and `D-n` citation resolves to something in the run record
- every finding has an `ACTION` entry (a one-line imperative for the plan table)
- both artefacts cite the same number of findings as the run record holds
- severity totals agree across run record, report and deck
- the verdict appears, and appears once, in prose
- no frame opens without a lede, every section opens with a band, and each
  band sits at the top of its frame
- none of the three measured scroll regressions is back: no pinned-frame
  machinery, no layout read in the scroll hot path, no infinite animation on a
  large or blurred layer
- the frame height floor is under a viewport and stat rows are an explicit grid

Add a check the first time a class of error gets past you. The gate is a record
of every way this build has been wrong before — which is why the presentation
checks sit beside the traceability ones. Every one of them is something a
reviewer caught first.

---

## The visual review — the build is not finished when the gate is green

Every check in `verify.py` is about a number. Not one of them can see that a
label was sliced off at the edge of a tile. The failure mode this produces is
specific and has happened: a build that is **arithmetically perfect and visibly
wrong**, shipped because the terminal said `0 failed`.

So there is a second gate, and it is not optional. **You have not finished
until the visual audit is clean at every width, with the deck stressed.**

```
python -m http.server 8801 --bind 127.0.0.1 --directory out
```

then open `http://127.0.0.1:8801/<deck>.html?audit=stress` and read the panel
that appears along the bottom. Resize and re-run with `__audit('stress')` in
the console at each of **1920, 1440, 1280, 1024, 768, 390**. A clean audit at
one width proves nothing about the others — the grids change column count
between them, which is exactly where layout breaks.

It reports five things, and each is a thing a reader would have noticed:

| | |
|---|---|
| `clipped` | an `overflow:hidden` ancestor is cutting content off. The silent one: no scrollbar, no ellipsis, just a missing word |
| `spill` | a visible leaf painting outside its frame, and not inside anything the reader can scroll to reach |
| `hairline` | text under 9px, which is decoration pretending to be prose |
| `empty` | a frame with a heading and nothing visible under it — a failed reveal, or a content-pack list nobody filled |
| `collide` | two visible text boxes on top of each other |

### Why `?audit=stress` and not just `?audit`

**Run it stressed or the run is close to worthless.** The audit swaps the
deck's labels for the longest ones the canvas can actually produce before it
measures. This matters more than anything else on this page: at the time it was
written, the deck was clean at all six widths with the smoke pack's short
placeholder text in it, and **all eight go-live gate tiles were slicing the
dimension name off** the moment a real name went in. A pill was `white-space:
nowrap` inside a tile with `overflow:hidden`, so the label was cut mid-word with
nothing to say it had been. The go-live gates are the most-read frame in the
deck. Short prose in the content pack hides this completely, and the next
engagement's prose will not be short.

### Two things the audit will not do, and why you should not make it

**It does not trust a rectangle.** Everything inside a closed `<details>` still
returns a full `getBoundingClientRect()`, so a plain overflow sweep of this deck
reports 23 dimension panels spilling 167px over the cards beneath them — all of
it invisible, none of it real. Nothing is reported unless `checkVisibility()`
agrees it is on screen. Likewise an inline element that wraps has a bounding box
spanning both lines and the whole column, which encloses every neighbour on the
first line; collisions are measured on `getClientRects()` line boxes instead.
Both guards are gated in `verify.py`. An audit that cries wolf is an audit
nobody runs twice, and that is a worse outcome than having no audit.

**It does not fail the build.** Layout is only real in a browser, at a width,
and the plugin installs on `uv` alone — adding a headless browser to lint one
HTML file is a bigger dependency than the thing being linted, and it would still
only measure the widths someone remembered to list. So the audit ships inside
the deck, costs nothing until asked for, and a person runs it. That person is
you. `verify.py` gates that the audit is still *present*; it cannot gate that
you looked.

### When it reports something

Same rule as everywhere else here: **fix the cause, never the check.** If a
label does not fit, give up the tracking before the size, and give up the size
only as far as the 9px floor — and never truncate. A clipped dimension name is a
lost fact, and an ellipsis is only a politer way to lose it. If you are about to
raise a threshold to make the panel go quiet, you are about to ship the defect.

---

## What the artefacts must contain

Beyond the scores, these earn their place and should not be dropped to save
effort. Each exists because a real reader asked for it.

**An assumptions register and a dependencies register.** Numbered `A-n` and
`D-n`, each with the party who can close it and the risk if they don't. A report
that states conclusions without stating the floor underneath them is not
auditable. On the reference engagement there were 19 and 21.

**A corrections register.** Every claim the assessment made and later changed,
kept rather than quietly edited out — including the ones that went in the
delivery team's favour, and especially the ones that were the assessor's own
fault. Maintain it always: a reviewer who cannot see what they changed their
mind about cannot calibrate.

*Whether it ships is a separate decision, and it is the client's context that
decides.* `content/deck_text.py` carries `SHOW_SELF_REVIEW`. Set `False`, the
deck drops the corrections register and the two-reviewer comparison and nothing
else. The line to hold, because it is easy to over-cut:

| | |
|---|---|
| **What the review got wrong** — its own errors, withdrawals, reviewer-versus-reviewer QA | may come **out** of a client artefact |
| **What the review could not reach** — access refused, modules that would not run, anything read as text rather than observed | **stays in**, always, and should be the first thing on its frame |

The second is load-bearing for how much weight a reader should put on any
score; the first is the reviewer grading themselves, which reads as noise to
someone being asked to act. When you are told to cut candour, sort every
passage into those two buckets before deleting a word, and reframe rather than
delete where a finding is embedded in self-narration. Then grep the **built**
artefacts, not the sources — on the reference engagement most of the offending
prose was not in the authored files at all, it was in the run record's own
finding notes and dimension evidence.

**A candid chapter.** Same evidence, said the way you would say it across a
table. House style is in the docstring of `content/candid.py` — read it before
editing. The short version: say the thing, give credit by name, own the mistakes
before someone else finds them, and no word that would not survive being said
out loud.

**An impact-against-effort view, and a discipline on every finding.** A
ranked list tells a reader what matters. It does not let them *plan*, and
planning is the entire point if the audience is a delivery team building the
next phase. Two fields do almost all the work here:

- **Severity against complexity, as a grid.** Both are already on every
  finding; nobody had ever crossed them. The high-severity/low-effort corner
  is the answer to "where do we start on Monday" and it should be painted on
  the page, not left to be found.
- **One discipline per finding** — OutSystems development, agentic/prompt
  engineering, platform configuration, model selection and tuning, governance
  and decisions, test assets. Tag by where the **work** lands, not where the
  symptom shows. This is the field that answers "who does it", and it changes
  the conversation from "there are 80 things" to a staffing plan.

Expect the governance share to be large and **do not spread the tags to make
the split look balanced.** Work that produces a document, a decision or a
named owner is resourced completely differently from a dev ticket, and it is
exactly what silently does not get done when it is filed among dev tickets.
Discovering that a third of the backlog is not development work is one of the
more useful things this view produces.

**A plain-English ask list for the client's technical lead.** Separate file, not
a chapter. What to ask for, why it matters, and honestly which asks are two
minutes and which are two weeks. Rank the cheap-and-high-swing ones first — the
questions where a one-sentence answer decides whether a finding is Critical or
nothing. On the reference engagement four of those existed and each was worth
more than a week of further reading.

**A method-accountability section.** How the assessment was run, and where the
method itself failed. See below.

---

## The method failure to design against

This is the most valuable thing in this skill. Read it before you start, not
after.

The reference engagement was worked **finding-first**: read the richest authored
prose — prompts, rule definitions, tool descriptions, design documents — and
follow what it points at. That produces good findings quickly and it is how most
reviews are done.

It has one failure mode and it is not recoverable by working harder. **Nothing
in a prompt points at a subsystem the prompt does not know about.** A second
reviewer found a conversation-memory table that the report had explicitly and
wrongly said did not exist anywhere in the solution. Worse than missing it: its
absence had been written up as a point in the solution's favour.

The pass that catches this is **vocabulary-first**, and it is dull:

> Take every concept the canvas cares about. Search all modules for each term.
> Account for every hit, not every interesting hit.

Run afterwards, it took under an hour and returned twelve more subsystems that
had never been read — including a sanctions check that turned out to be a
spreadsheet the model parses, a switch deciding which policy checks run at all,
and photographs of the applicant's house entering the credit decision. Two of
the twelve ran in the delivery team's favour.

Then the same test was applied to the assessor's own document pack, and found
two more: one supplied workbook, filed as commercial paperwork and never opened,
which turned out to contain the resource plan pricing security compliance and
automated testing at zero days. That single document reframed half the report —
the assurance work had not been dropped under deadline pressure, it was never
bought.

**So: run the vocabulary sweep first, not last. And open every document you were
given, including the ones that look like paperwork.** Sixteen of that
engagement's findings came from three exercises that all ran after the report
was otherwise complete.

Two more things worth carrying forward:

- **Get a second reviewer.** The single most consequential correction came from
  one. Merge their findings honestly in both directions: adopt what survives your
  evidence, and set aside the rest with the reasoning shown, their finding
  attached. Telling a build team they wrote a bug they did not write costs the
  same credibility as missing one they did.
- **Say what you could not see.** Distinguish "we confirmed this is unsafe" from
  "we could not confirm this is safe". The second is the honest position far more
  often, and pretending otherwise is the fastest way to lose the room.

---

## The security sweep

Standing feedback from Pedro, and it is right: this needs to go deeper on the
security side — injection, XSS and the rest. The vocabulary sweep above finds
subsystems nobody read. It does not find unsafe ones, because a subsystem can
be fully read and still never assessed as an attack surface. That is a
separate pass with its own checklist, and it runs before you believe the
finding list is complete.

**Enumerate every point where content the subject does not control reaches
something that acts on it.** Not the user input field. The user input field is
where everybody tests, and on the reference engagement it was the one path
that was not the problem.

| Surface | The question | Reference finding |
|---|---|---|
| Retrieved web content | Can the agent fetch a URL influenced by applicant-supplied text? Is there a domain allowlist? | Firecrawl reachable from an employer name or address, no allowlist |
| Uploaded documents | Does a model convert them, and does that output enter a later model's context? | four parsers emit "Meta raw MD JSON" straight into the decisioning context |
| Prompt defaults in config | Is a system prompt stored as a site property or DB row? Then it is an unversioned standing instruction, and whoever can write that row can write the prompt | a 624-char extraction prompt shipped as a site-property default |
| Model output rendered as UI | This is the XSS one. If model output reaches a browser, the model is an untrusted input source | — |
| Model output reaching an interpreter | SQL, a shell, a template, a file path, an HTTP call | — |
| Tool and connector supply chain | Who can add a tool or change its description? A tool description is prompt text | no provenance requirement |

**The shape to look for is the same every time:** untrusted content → into a
model's context with no fence → model output gates something that matters. If
retrieved or extracted content occupies the same message stream as the
instructions, with no provenance marker, a crafted page is indistinguishable
from a directive. That is OWASP LLM01 / ASI01 and it is the single most
common finding shape in this class of system. Say what it costs in the
subject's own terms — not "a leaked string" but "an influenced lending
decision".

Two failure modes in how this gets *reported*, both worth avoiding:

- **"No injection testing" is a weaker finding than the path it leaves
  untested.** Name the specific unfenced route and what it reaches. An absence
  of testing is a process finding; a reachable path to a credit decision is an
  engineering one, and only the second gets fixed.
- **Check whether security was ever bought before calling it neglect.** On the
  reference engagement the SOW excluded independent security review by name
  and the sizing workbook funded zero security days. That reframes the whole
  chapter: the work was not dropped under deadline pressure, it was never
  scoped. Read the commercial paperwork — that finding was sitting in an
  unopened spreadsheet.

Distinguish, in the write-up, a runtime control that is *configuration* from
one that is *build*. Platform-level injection guardrails that ship switched
off do not produce a threat model, but the runtime half of the finding may be
a setting rather than a project.

### The artefact you are producing is itself an attack surface

This one is ours, and it is easy to miss because the deliverable does not feel
like software.

A health check quotes the subject's own strings at length — prompt text,
config defaults, error messages, entity names, code excerpts — and renders
them into an HTML file that gets emailed to executives and opened in their
browsers. **Auditing a system that contains a hostile string must not mean
executing it in the reader's browser.** A report on a compromised system is
exactly the document most likely to be carrying a payload, and it arrives
pre-trusted, from the consultancy, as an attachment.

Measured on this engine rather than assumed, by rebuilding the whole deck from
a run record with all 652 string fields poisoned:

- **The deck was clean.** 470 payload instances reached the HTML, all 470
  inert. Every run-record path in `gen_deck.py` already goes through
  `E = html.escape`. Good, but it was luck rather than policy — nothing tested
  it.
- **`diagrams.py` was not.** Every SVG `<text>` node and both `aria-label`
  attributes interpolated raw. The attribute case was a genuine break-out: a
  value containing `"` closed the attribute and the rest parsed as live
  markup. Its inputs come from the content pack, so it was latent rather than
  live — and the content pack is exactly where a consultant pastes a client's
  module name or error string. Now escaped through `_x()`.
- **The intermediate markdown still emits finding fields raw.** The docx is
  unaffected (python-docx escapes on write), so this only bites if the `.md`
  is rendered anywhere — GitHub, Confluence, a preview pane. The same fields
  are unquoted inside pipe-delimited tables, so a `|` in a subject string
  silently corrupts a table.

Two checks now gate it, and both are **active probes, not greps** — the defect
is an absence and you cannot grep for an absence. One renders the diagrams
with `"><script>alert(1)</script>` and asserts the payload comes back inert;
one scans the built deck for any inline event handler outside the single
script block we emit. Both were confirmed to **fail** on the real defect
before being trusted to pass, which is the same rule the overlap detector
taught: a check that returns green proves nothing unless it has just been
shown to go red.

Do not respond to this by escaping everything. Frame ledes and candid prose
are author-written and carry intentional `<b>`. The boundary that matters is
**author-controlled prose may carry markup; subject-derived prose may not** —
and if one code path renders both, that path is the bug.

---

## The scale sweep

The same structure as the security sweep, and it exists for the same reason:
scale is one dimension on the canvas (17) but the evidence for it is scattered
across a dozen others, so scoring it by reading its own dimension alone
produces a thin, obvious finding. On the reference engagement sixteen of
eighty findings touched scale vocabulary and only two of them sat on
dimension 17.

**Why this needs its own pass.** A proof of concept is demonstrated at n=1. Not
one thing about it is wrong at n=1 — that is what it was built to do. Almost
every scale defect is therefore *an absence rather than a mistake*, which means
it will not appear in a code review, will not appear in a demo, and will not
appear in a defect list. It appears the first week of production and it
presents as something else entirely.

### What to probe

| Probe | The question | What a PoC almost always shows |
|---|---|---|
| Stated expectation | Is there a volume figure and a latency budget per step? | The only numbers present are the *human* baseline the solution replaces — a comparison, not a target |
| Throttling values | Are the concurrency and sleep settings real limits or placeholders? | Round, enormous numbers. Five million concurrent documents is not a limit, it is an unanswered question |
| Provider rate limits | What is the headroom, and what happens on exhaustion? | Undefined. The quota is shared across the whole agent cohort, so agents contend with each other |
| Fan-out | Where does one input become many calls, and does it multiply? | Multiplicative fan-out with no bound and no idempotency key at any multiplying step |
| Context growth | Does context grow with document count or turn count, against what ceiling? | Unmeasured. No token budget, so the ceiling is discovered in production |
| Cost per run | Is there a per-run token or cost ceiling? | None, so cost telemetry has no denominator and unit economics cannot be computed |
| Retry behaviour | Do retries have backoff and a cap? | Retry on failure, no cap — the classic retry storm, which converts a blip into an outage |
| Queue depth | Is there a bound and backpressure, or an unbounded queue? | Unbounded. Work is accepted faster than it completes and the queue is the failure |
| Timeout behaviour | What does a step do when a dependency is slow rather than down? | Undefined; slow is the case nobody designs for, and it is more common than down |

### The two things that make agentic scale different

Say these explicitly in the write-up, because a reader who has scaled
conventional systems will assume they already know this chapter.

- **The quota is shared and the contention is internal.** Six agents plus a
  router against one provider quota means the system competes with itself.
  Conventional load shedding assumes independent callers.
- **Cost scales with tokens, not with requests, and tokens scale with context.**
  So cost per run grows with document size and conversation length, not with
  traffic. A system can be affordable at ten runs a day and unaffordable at
  eleven if the eleventh has a long attachment. This is the surprise that ends
  pilots.

### Where it cross-references

Scale findings almost always co-locate with another dimension, and the
cross-reference is the finding:

- **Reliability (16).** If errors are swallowed, rate-limit exhaustion does not
  present as failure. It presents as *checks silently not applied* — a correct
  looking answer produced by a step that never ran. This pairing is the single
  most dangerous thing the scale sweep finds, and neither dimension shows it
  alone.
- **Cost & unit economics (23).** No per-run ceiling means no denominator.
- **Observability (20).** If throughput and latency are not emitted, the scale
  position cannot be measured later either, so the finding is permanent until
  instrumentation lands.
- **Model selection (15).** A family label rather than a pinned version means
  latency and cost can change under you without a deployment.

### Reporting it

**Do not report scale as "no load test".** That is a process finding and it gets
scheduled. Report the specific unbounded thing and what it reaches — the
multiplicative fan-out, the placeholder that is not a limit, the shared quota
with undefined exhaustion behaviour. Those are engineering findings and they
get fixed.

Be accurate about complexity, because these split unusually widely. Stating a
volume expectation is a governance conversation of an afternoon; bounding a
fan-out is a small code change; load testing a system with no test environment
is genuinely expensive. Do not let the third set the complexity of all three.

**A note on the canvas.** Dimension 17 is not one of the eight gates, so a
solution can score L1 on scale and still not have its verdict held back. On the
reference engagement that is exactly what happened. That may be correct — it is
a real question whether scale belongs in the same class as identity and
boundary enforcement — but a reviewer should notice when they are reporting a
scale position that the verdict is structurally ignoring, and say so in the
narrative rather than letting the arithmetic quietly absorb it.

---

## Design constraints on the HTML

Learned by getting them wrong first. All are enforced in `engine/deck_theme.py`.

- **One file, no script beyond a single inline block, no external asset.** It
  gets emailed. It has to work from a Downloads folder with no network.
- **Reveals are one-shot and latched.** `animation-timeline` reveals with
  `fill: both` are bidirectional — they un-reveal on the way back up, which
  leaves most of the document at `opacity: 0` at any given scroll position and
  makes deep links land on blank frames. Use an IntersectionObserver that adds a
  class once and never removes it, plus a backstop that latches anything already
  scrolled past, because a fast scroll outruns the observer.
- **Count your always-live animations.** 176 concurrent scroll timelines is
  janky on a good laptop. Four is not.
- **`backdrop-filter` is the expensive one.** 122 of them on one page is
  measurable lag; a gradient over a translucent fill looks the same and costs
  nothing. Same for full-viewport `mix-blend-mode` and animated 90px blurs.
- **Cap the registers.** Reference tables read end to end were 40% of the
  document height, and the page was not dropping frames — it was simply too
  long to traverse. `.scrollbox` caps them at `62vh` with internal scroll and a
  `@media print` override that restores full height. This cut the reference
  engagement's deck from 60,425px to 43,884px with nothing removed.
- **Do not pin frames, and never read layout in the scroll handler.** Capping
  the registers was not enough; the reviewer said it was *still* not smooth,
  and the second pass found three separate causes, none of them frame rate.
  (a) Four frames were pinned to the top for roughly two viewports each,
  reserving 8.4 viewports of scroll in which nothing on screen moved — and the
  guard that demoted an over-tall pinned frame made the deck lay out
  differently at 1440×1000 and at 1512×830. Every frame flows now.
  (b) The scroll handler read `document.scrollHeight` to decide whether its
  cached offsets were stale, which forces a synchronous layout of a 40,000px
  document sixty times a second. Invalidate from a `ResizeObserver` instead;
  never poll a layout property from the hot path.
  (c) Three blurred orbs up to 749px and a 60vw masked conic gradient were on
  `infinite` animations, so the compositor never reached idle while the tab was
  open, scrolling or not. Static now; the only infinite animations left are two
  affordances a few pixels across.
  All three are gated in `engine/verify.py`, because all three are what someone
  reintroduces while adding one more nice touch.
- **Give stat rows an explicit grid.** A wrapping flex row of four figures
  breaks 3 + 1 and orphans the last one against a clipped edge. `.row:has(>
  .stat)` is a grid whose column count is set from the number of children, so
  no row length can orphan.
- **Keep the frame height floor under one viewport.** A frame that reserves a
  whole screen for four lines of text is what makes a deck feel padded. Frames
  size to their content with a floor, and the floor stays below a viewport.

- **Design the chrome for 1097×583, not for your monitor.** A 1920×1080
  laptop at the Windows 11 default 175% scaling reports 1097 CSS px. That is
  the common case. Three defects lived there unnoticed while every check at
  1440 and above passed: the fixed left tick rail was 618px tall in a 583px
  viewport so its first and last ticks were off screen and unclickable; its
  60px-wide container sat on top of the text column, which starts at `3.4vw`
  and so only clears 60px above ~1765px; and the header's section nav is
  `overflow: hidden`, so when it ran out of room it silently dropped its last
  section — a whole part of the deck became unreachable with nothing on
  screen saying it existed. Size a full-height rail in `vh`, give it
  `pointer-events: none` with `auto` on the ticks only, widen the text gutter
  over exactly the band where the column is flush to the viewport, and when a
  fixed header is short of room drop the redundant element rather than
  letting a nav clip. The current-frame label is the redundant one: the nav
  already marks the section and the frame's own `h2` says the same words.

### Every frame has to explain itself

The other half of that same review was that the deck was not explained: you
land on a grid of tiles or a table and are never told what you are looking at.
Two rules, both gated:

- **Every section opens with a band** stating what that part is, what it
  contains, and who should read it — a reader five minutes into a long scroll
  needs to be told when the subject has changed. The band is the first thing
  inside its frame, before the frame's own eyebrow, or it reads as a footnote
  to the previous subject.
- **No frame opens cold.** Every frame carries a lede in prose, before its
  first chart or table, saying what the reader is looking at and what to take
  from it. The title card is the only exemption.

The gate here only asserts a lede *exists*, which is easy to satisfy badly.
Read them all end to end at least once: on the reference engagement that found
one lede duplicated verbatim onto a second frame and three cluster frames
sharing a single sentence. Fix by deriving the sentence from the run record —
a derived lede cannot drift, and it forces the sentence to say something
specific to that frame. Where a count lands mid-sentence, spell small numbers
out and make the grammar agree with them; `"%d of its %d dimensions are gates"`
renders as "0 of its 4" and reads as machine output.
- **Diagrams are generated from the run record, never hand-placed**, so a
  re-score redraws the picture and the picture cannot disagree with the tables.
  Animate stroke-dashoffset and opacity only; both composite.
- **It has to print.** Every visual decision has a print override.

### Measuring it honestly

Three measurements that look like good news and are not:

- A rAF-paced synthetic scroll returns a flat 60fps because it is rAF-gated. It
  is measuring your loop, not the page.
- Setting a custom property on `body` to time a style recalc invalidates every
  node in the document, so it overstates compositing cost badly.
- **Headless Chrome throttles `requestAnimationFrame` to about 1 fps.** Any
  rAF-based FPS probe run headless is worthless — it will report a catastrophe
  on a page that is fine, or nothing at all. Probe structure and instrument
  properties instead.

If the usual browser tooling is unavailable, the Chrome DevTools Protocol over
a hand-rolled WebSocket is about 130 lines of stdlib and does what
`chrome --headless --screenshot` cannot: run an expression before the capture,
so one call both measures and screenshots. Two traps in that setup. The
capture happens after the expression returns, so a smooth `scrollTo` issued in
the expression has not taken effect in the values that same call reports. And
frames reveal on IntersectionObserver, so jumping deep into the document
screenshots blank space — force the reveal class onto every frame first.

What actually diagnoses it: count the elements. Concurrent animations,
`backdrop-filter` elements, blend modes, sticky elements, computed opacity of
everything inside a frame. Structure, not timing.

---

## Traceability

Non-negotiable, and easy to get wrong because the two artefacts number things
differently.

The report numbers findings by cluster position (1.1, 1.2, 2.1 …) because that
is what the template wants. The run record numbers them `F-n`. Prose in both
artefacts cites `F-n`. **So the report must carry an `F-n` Ref column in its
findings table and its action plan table, and the `F-n` id in each finding's
detail block** — otherwise every `F-n` citation in the Word document is
unresolvable on paper. This was caught by the consistency gate, not by reading.

Never leave an owner column blank without saying why in the same table's
preamble. On the reference engagement every row read unassigned, which was
correct — there was genuinely no named accountable owner to assign work to — and
that fact is itself a Critical finding. Say so; do not let it read as a template
that was not filled in.

---

## Starting a new engagement

1. Copy `content-template/` to `content/` next to your run record.
2. Fill `brand.py` — client, subject, colours.
3. Score the solution using the `evaluate-agentic-maturity` skill. Do not write
   any prose yet.
4. Run the vocabulary sweep before you believe the finding list is complete.
4b. Run the security sweep. Enumerate the untrusted-content surfaces, not the
   input field. Open the commercial paperwork and find out whether security
   was ever funded before you write it up as neglect.
4c. Run the scale sweep. Nine probes, and read the throttling values before you
   accept that a limit exists. Cross-reference dimension 16 — swallowed errors
   turn rate-limit exhaustion into checks that silently did not run.
5. Write `content/narrative.md` and `content/candid.py` against what you found.
   Numbers go in as markers.
6. Fill `content/actions.py` — one imperative per finding. The build fails
   without full coverage, on purpose.
6b. Decide `SHOW_SELF_REVIEW` in `content/deck_text.py`. Default `True`. Set it
   `False` for a client artefact where the reviewer's own QA is not the
   subject. It never removes a finding, a score or an access limit.
7. Fill `content/registers.py` — the assumptions, dependencies and corrections.
   This is the largest content file and the most engagement-specific; nothing in
   it can be derived from the code, because it records what you could not see
   and who can close it.
8. Fill `content/diagram_data.py` — the pipeline stages, the external feeds, the
   control gaps, the sequence. The radar needs nothing; it reads the run record.
9. `uv run --with python-docx python engine/build_all.py`. Fix whatever the
   gate says.

`content-template/` ships with `report_template.docx`, the PhoenixDX report
template `brand.DOCX_TEMPLATE` resolves to. Copying the pack carries it along,
so the Word build works from a clean checkout. Point `DOCX_TEMPLATE` at an
absolute path only if an engagement needs a different template, and never at a
path outside the repository -- that is how the template went missing before.

Everything under `content/` is per-engagement. Nothing under `engine/` should
ever mention the client, the solution or a number. If you find yourself editing
`engine/` to get an engagement out, that is a signal the content boundary is in
the wrong place — move the boundary, do not fork the engine.

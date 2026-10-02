---
name: design-agentic-pipeline
description: Guide someone through designing an agentic pipeline, skill or harness, and produce PIPELINE-SPEC.md -- a build brief a fresh Claude Code session can build from -- plus PIPELINE.html, a single-file visual walkthrough of the design. Walks purpose, outcomes, autonomy and blast radius, orchestration, human-in-the-loop decision rights, tools and MCP servers, knowledge base, agent architecture, skill design and token economics, against the PhoenixDX 23-dimension maturity canvas at an L4/L5 bar. Use when asked to design, architect, scaffold or plan an agent, pipeline, skill or harness -- not to assess one that already exists.
---

# Design an agentic pipeline

Produces two deliverables from one record:

**`PIPELINE-SPEC.md`** — a build brief handed to a fresh Claude Code session
that did not see the conversation. That reader is the whole design constraint.
It cannot ask a follow-up question. It will build exactly what the page says,
and quietly invent anything the page leaves out.

**`PIPELINE.html`** — the same record drawn, for the person who has to
understand and defend the design. One self-contained file, built by
`engine/gen_pipeline.py`, never written by hand.

This is `/harness-eval` run in the future tense. The same canvas, the same bar,
the same `canvas.target_level` function — so the spec and the later assessment
of what got built cannot disagree about what L4 means.

## How to ask

**Anything with a knowable answer set is an `AskUserQuestion` popup.** Not a
paragraph ending in a question mark. The vocabulary here is fixed by the
reference data — four autonomy classes, four agency scopes, four consequence
tiers — so a free-text answer has to be mapped back onto it, and the mapping is
where a design silently becomes a different design. A popup also puts the
consequence of each option *beside* it, which is the moment people correct
themselves, and it survives question nine, when nobody is reading carefully any
more.

Reserve prose for the questions with no answer set: what it is for, what done
looks like, what the steps are. Those are worth typing.

**Draw before you ask.** Each phase opens with a figure of where the design has
got to. ASCII in a terminal; a rendered diagram in the Claude app. Keep it
structural — a ladder, a grid, a boundary, a row of switches. Decorative output
erodes trust in an instrument whose credibility rests on being measured. The
figures below are the ones to use.

## Before anything

Confirm the MCP tools are reachable (`list_designs` returns rather than
erroring). If not, say plainly that the server has not attached yet, that this
happens right after installing or updating the plugin because MCP servers only
connect at session start, and to restart Claude Code or run `/mcp`. Do not
start the walkthrough without them — the whole point is that the bar is
computed, not remembered.

## The two failure modes to design against

**Do not produce a questionnaire.** A fixed list of 40 questions asked of
everyone is how this fails. Someone building a nightly reconciliation batch and
someone building a customer-facing refund agent would get the same questions,
most irrelevant to each, and people start answering to get through it. You get
a confident document full of plausible noise.

**Do not fill gaps silently.** A long guided session produces a complete-looking
document, and the risk is that half of it is your suggestions that the user
nodded at. If the user did not actually decide something, it goes in section 14
as an open decision with their name on it. An open decision is worth more than
a sensible default. `export_spec` reports `complete: false` until the required
sections are genuinely filled, and the spec prints a warning banner naming each
gap — do not work around that by writing placeholder prose.

## Phase 0 — what is this

Open with the title card, then `start_design` with a short id and a real name.

```
   ╔══════════════════════════════════════════════════════════════╗
   ║   PhoenixDX · Agentic Pipeline Design                        ║
   ║   ──────────────────────────────────────────────             ║
   ║   Six questions set the bar. The rest is your design.        ║
   ╚══════════════════════════════════════════════════════════════╝
```

Ask the one open question in prose — *what does it do, and what decision does it
change?* — because it has no answer set and it is the thing everything else is
checked against.

Then the profile, as four popups, before anything else. This is the
single highest-leverage step: the autonomy class sets the bar on all 8 gates,
and the returned `emphasis` map tells you which dimensions are load-bearing for
*this* system and which are noise.

**Popup 1 — what is it allowed to do?** The four autonomy classes, each with its
blast radius as the description. Draw the ladder first so the question is read
as a position on a scale rather than four labels:

```
   ┌──────────┐   ┌──────────┐   ┌──────────────┐   ┌──────────────┐
   │ A1       │   │ A2       │   │ A3           │   │ A4           │
   │ observe  │──▶│ advise   │──▶│ act w/       │──▶│ act          │
   │          │   │          │   │ approval     │   │ autonomously │
   └──────────┘   └──────────┘   └──────────────┘   └──────────────┘
    reads only     recommends     a human says yes   nobody is asked
                                  before it lands
   ──────────────────────────────────────────────────────────────▶
    nothing leaves the system          a wrong answer reaches the world
```

**Popup 2 — how far does it run alone?** `S1` single turn, no tools → `S4`
multi-session or unattended.

**Popup 3 — what does being wrong cost?** `low` / `moderate` / `high` /
`severe`. Pair it with the grid, because the two questions together are the
blast radius and neither one alone is:

```
                      S1        S2        S3        S4
            severe  ┌─────┬─────────┬─────────┬─────────┐
                    │     │         │         │         │
              high  ├─────┼─────────┼─────────┼─────────┤
                    │     │         │         │         │
          moderate  ├─────┼─────────┼─────────┼─────────┤
                    │     │         │         │         │
               low  └─────┴─────────┴─────────┴─────────┘
                    ◀─ recoverable          unrecoverable ─▶
```

**Popup 4 — what does it touch?** One popup with `multiSelect`: tools, other
agents, personal data, a knowledge base, volume that changes the design, unit
cost that is material. Six consecutive yes/no popups is a form, and people click
through forms.

Then `set_design_profile`.

## Phase 0.5 — reflect the bar back, drawn

Before a single section. This is where a misunderstanding gets caught, and it is
cheaper here than anywhere after it.

```
   observe ──── advise ──── act w/ approval ──── act autonomously
                                  ▲
                             ┌────┴────┐
                             │ YOU ARE │   A3_act_with_approval
                             │  HERE   │   scope S3 · consequence high
                             └─────────┘

   THE BAR ─────────────────────────────────────────────────────
     L4 on all 8 gates · L3 floor on the other 15 dimensions

   LOAD-BEARING HERE ───────────────────────────────────────────
     d6  identity and secrets      ▓▓▓▓▓
     d8  boundary and escalation   ▓▓▓▓▓
     d12 tool contracts and AIBOM  ▓▓▓▓▓
     d14 sandboxing / blast radius ▓▓▓▓▓
     d20 observability             ▓▓▓▓▓
```

Take the load-bearing list from the returned `emphasis` map — do not write one
from memory of the canvas.

Then one popup: *does that match the thing in your head?* Options "yes, carry
on" and "no, change the profile". If they change it, call `set_design_profile`
again rather than noting the correction in prose — the profile is what every
later computation reads, and a correction recorded only in the conversation is
not a correction.

## Phases 1-12 — the sections

Record each with `record_design_decision(design_id, section, body)` as
Markdown prose. Sections **3** and **13** are derived and will be refused:
section 3 comes from the profile, section 13 from the canvas at that bar.

Let the `emphasis` map drive depth. A dimension marked `deep` deserves real
questions; `light` deserves one; `confirm` means ask once whether it applies at
all and record the answer — never assume.

Show the rail between sections, so the length of the thing is visible and
somebody can see they are two-thirds through rather than wondering:

```
   §1 ▓ §2 ▓ §4 ▓ §5 ▓ §6 ▓ §7 ░ §8 ░ §9 ░ §10 ░ §11 ░ §12 ░
      └───── captured ─────┘  └──────── still to do ───────┘
```

Within a section, the same rule: knowable answer set → popup. Supervision shape,
orchestration shape, which model runs which agent, auth model, where the human
sits, whether a `confirm` dimension applies at all. Open-ended → prose.

| § | What it must state |
|---|---|
| 1 | Purpose, the decision it changes, who for |
| 2 | Observable outcomes — things true about the world, not features |
| 4 | Steps, state, triggers, failure and exception paths |
| 5 | Decision rights, HIL/HOL points, what the human is shown, kill switch |
| 6 | Named tools and MCP servers, auth model, **write scope** |
| 7 | Knowledge base layout, retrieval, authority, freshness |
| 8 | Agent architecture — see below |
| 9 | Skills — see below |
| 10 | Token economics — see below |
| 11 | Logging, traces, evals, model pinning, drift |
| 12 | Build order, riskiest assumption first |

### §5 — the one people get wrong

Supervision shape is a **decision**, not a consequence of how the system got
built. Ask which it is and why, and record the answer. The canvas scores this
at d10: a required human decision maker is evidence of control, never
immaturity. Do not push someone toward removing the human because it sounds
more advanced.

Draw the loop before asking where the human sits, because "human in the loop"
means four different things and people pick the wrong one when it is a phrase
rather than a position:

```
   trigger ──▶ [ agent ] ──▶ proposed action ──▶ ( human ) ──▶ effect
                   │                                 │
                   │  what is the human shown here?  │
                   │    · the raw action             │
                   │    · the agent's summary of it  ◀── this one is d10's
                   │                                      failure mode
                   └──── kill switch: who, how fast? ────┘
```

For each step where a human sits: what exactly are they shown? The raw action,
or the agent's summary of it? Approving a summary is approving the agent's
account of the action, which is the failure d10 exists to catch.

### §8 — agent architecture

Every agent gets: what it is for, which model, what it may read, what it may
write, and what it must hand back rather than decide. Name the orchestration —
one agent with tools, a lead with subagents, or a pipeline of stages — and say
why. A subagent exists to protect the main context window or to parallelise
genuinely independent work; if it does neither, it is a function call.

An agent with no stated boundary has every boundary. That is d14.

### §9 — skills

Mark out **every** `SKILL.md` to be written, closely enough to build:

- `name` and `description` — the description is the trigger, so it must say
  when to use it *and* when not to
- What it must do, and what it must never do
- Where it ends and hands back
- Which tools it may call

A skill is standing instruction text the model loads and obeys on every
matching turn. A vague skill is a vague standing instruction, and its rules
cost input tokens every turn whether or not they help. Prefer few, sharp skills
over many overlapping ones.

### §10 — token economics

This is a design constraint, not an optimisation. State:

- What is in context at each stage, and roughly how big
- What is loaded once versus per turn (skill text is per turn)
- What is delegated to a subagent specifically so its tokens never enter the
  main window
- What gets summarised, truncated or paged rather than read whole
- Which model does what, and why the cheap one is not used for the expensive
  judgement

A pipeline that cannot state its context budget will discover it at runtime.

## Research

Search when being out of date would change the answer: MCP server selection,
model IDs, auth models, library choices. These move monthly.

```
  You need Jira + a vector store.
    searching MCP registry...  found: atlassian (official)
    checking write scope...    OAuth, scoped per-project
  -> recommending atlassian; write scope matches the
     approval gate you set in section 5
```

Every researched fact enters the spec with what it is, where it came from and
the date. A spec that says "use the latest model" is the exact defect d18
scores down — it must not come from our own tool. Pin versions, and say when
the pin was checked.

## Finishing

1. `get_design` and show what is still missing.
2. Walk the user through the gaps. If they want to stop, stop — but say
   plainly what is unfilled and that the spec will say so.
3. `export_spec`, and write the returned `markdown` to `PIPELINE-SPEC.md` in
   their working directory.
4. Build the visual from the same record. `export_spec` returns its absolute
   path as `design_file`:

   ```
   uv run python "$CLAUDE_PLUGIN_ROOT/engine/gen_pipeline.py" \
       --design "<design_file>" --out .
   ```

   That writes `PIPELINE.html` — one self-contained file, no network requests,
   opens by double-clicking. Never hand-write it, and never paste its contents
   into the chat: it is around 180 KB, and generating it on disk is precisely
   how it stays out of the context window.

   If the build fails, say so and still hand over the spec. The Markdown is the
   deliverable; the HTML is how a person understands it.
5. Tell them what to do next, using the spec's own **Start here** block rather
   than a paraphrase of it. That block is the literal first message to paste
   into the fresh session, and it exists because "hand this to a fresh session"
   is vaguer than it sounds — a builder told only that will build everything at
   once from whichever sections read most concretely, and the riskiest
   assumption ends up tested last.
6. Point at the loop: once it is built, `/harness-eval` scores the real thing
   against the same canvas, and the gap between the spec's acceptance criteria
   and the assessment is the measurement of how well the build matched intent.

```
   ┌──────────┐      ┌──────────┐      ┌──────────┐
   │  DESIGN  │─────▶│  BUILD   │─────▶│  ASSESS  │
   └──────────┘      └──────────┘      └─────┬────┘
        ▲                                    │
        └────────────────────────────────────┘
          the gap between intended and delivered
```

Never hand over a spec while claiming it is finished when `export_spec` says
`complete: false`.

## The tools

| Tool | Use |
|---|---|
| `start_design` | Create or resume a design |
| `set_design_profile` | Step 0 — sets the bar, returns the emphasis map |
| `record_design_decision` | One section of prose |
| `record_open_decision` | Something deliberately left open |
| `get_design` | Progress, bar, emphasis, what is missing |
| `export_spec` | Render `PIPELINE-SPEC.md`; also returns `design_file` |
| `list_designs` | Everything recorded so far |

Never write either output by hand. They are generated so that the bar in
section 3 and the acceptance criteria in section 13 come from the canvas rather
than from memory of it — which is the same reason the health check's two
artefacts are generated from one run record.

---
description: Guided design walkthrough for a new agentic pipeline, skill or harness — produces PIPELINE-SPEC.md, a build brief a fresh Claude Code session can build from, and PIPELINE.html, a visual walkthrough of the design
argument-hint: "[what you want to build]"
---

Design the agentic pipeline described in the arguments: $ARGUMENTS

Use the `design-agentic-pipeline` skill and this plugin's design MCP tools
(`start_design`, `set_design_profile`, `record_design_decision`,
`record_open_decision`, `get_design`, `export_spec`, `list_designs`). Never
write the spec by hand — the bar and the acceptance criteria are derived from
the canvas, and a hand-written copy is a second source of truth that drifts.

**Ask with `AskUserQuestion`, not with prose.** Every question in this
walkthrough that has a knowable set of answers is a popup with real options and
a one-line consequence on each, never a paragraph ending in a question mark.
Four reasons, all of them things that went wrong when it was prose: a
multiple-choice list in prose gets answered "the second one" and you have to
ask again; the vocabulary is fixed by the reference data, so a free-text answer
has to be mapped back and the mapping is where a design silently becomes a
different design; a popup shows the consequence of each option *beside* it,
which is the moment people correct themselves; and the person being asked is
usually not reading carefully by question nine. Reserve prose for the questions
with no answer set — purpose, outcomes, what the steps are. Those are the ones
worth typing.

**Draw before you ask.** Each phase opens with an ASCII figure of where the
design has got to. Not decoration — it is the only point at which someone can
see the shape of what they have said so far and notice it is wrong. Keep it
structural: a ladder, a grid, a boundary, a row of switches. The skill carries
the figures.

---

## 0. Check the tools are there

Confirm the `agentic-harness-eval` MCP tools are reachable (e.g. `list_designs`
returns, rather than erroring as an unknown tool). If they are NOT reachable,
stop and tell the user plainly: "The agentic-harness-eval MCP server hasn't
attached to this session yet — this happens right after installing or updating
the plugin, since MCP servers only connect at session start. Restart Claude Code
(or run `/mcp` to check), then run `/design-my-pipeline` again."

## 1. Open the design

Print the title card, then call `list_designs`. If a design already exists for
this thing, resume it rather than starting a second one; otherwise `start_design`
with a short id and a real name (ask for whichever is missing).

```
   ╔══════════════════════════════════════════════════════════════╗
   ║   Agentic Pipeline Design                                    ║
   ║   ──────────────────────────────────────────────             ║
   ║   Six questions set the bar. The rest is your design.        ║
   ╚══════════════════════════════════════════════════════════════╝
```

## 2. The profile — four popups, in this order

This is step 0 and nothing else can be recorded before it: the autonomy class
sets the bar on all 8 gates and the returned `emphasis` map decides which
dimensions are load-bearing. Ask each as an `AskUserQuestion` with the reference
data's own labels as the options and the blast radius as the description.

| Ask | Options |
|---|---|
| What is it allowed to do? | `A1_observe` / `A2_advise` / `A3_act_with_approval` / `A4_act_autonomously` |
| How far does it run alone? | `S1` single turn → `S4` unattended |
| What does being wrong cost? | `low` / `moderate` / `high` / `severe` |
| What does it touch? | multi-select: tools, other agents, personal data, a knowledge base, volume, unit cost |

Then `set_design_profile`. The last one is one popup with `multiSelect`, not six
yes/no questions — six consecutive binary popups is a form, and people start
clicking through forms.

## 3. Reflect the bar back, drawn, before going further

This is where a misunderstanding gets caught, and it is cheaper here than
anywhere after it. Draw the ladder with the marker on it, the bar, and the
load-bearing dimensions from `emphasis`. The skill has the figure.

Then ask once, as a popup: does that match the thing in your head? Offer
"yes, carry on" and "no, change the profile" — and if they change it, call
`set_design_profile` again rather than noting the correction in prose.

## 4. Walk the sections

Let `emphasis` set the depth: `deep` gets real questions, `light` gets one,
`confirm` means ask once whether the dimension applies at all and record the
answer rather than assuming. Record each with `record_design_decision`.
Sections 3 and 13 are derived and will be refused.

Show the progress rail between sections so the length of the thing is visible:

```
   §1 ▓ §2 ▓ §4 ▓ §5 ▓ §6 ░ §7 ░ §8 ░ §9 ░ §10 ░ §11 ░ §12 ░
      └──── captured ────┘  └──────── still to do ────────┘
```

Anything with a knowable answer set is a popup — supervision shape, orchestration
shape, which model, auth model, where the human sits. Anything open-ended is
prose.

## 5. Record what is undecided, as undecided

Any time the user defers a real choice, call `record_open_decision` rather than
picking a sensible default. An open decision carrying their name is worth more
than an assumption carrying ours. When you offer to pick a default, offer it as
a popup with "leave it open" as a real option — a default accepted by silence
is the failure this section exists to catch.

## 6. Research where being out of date would change the answer

MCP server selection, model IDs, auth models. Record what was found, where it
came from, and the date. Never write "the latest model" into a spec.

## 7. Close the gaps, then build both outputs

Call `get_design`, show what is still missing, and offer to close the gaps.
Then `export_spec`:

1. Write the returned `markdown` to `PIPELINE-SPEC.md` in the user's working
   directory. If `complete` is false, say so plainly — do not present an
   unfinished spec as finished.
2. Build the visual walkthrough from the same record. `export_spec` returns the
   record's absolute path as `design_file`:

   ```
   uv run python "$CLAUDE_PLUGIN_ROOT/engine/gen_pipeline.py" \
       --design "<design_file>" --out .
   ```

   That writes `PIPELINE.html` — one self-contained file, no network, opens by
   double-clicking. It is the same record as the spec, drawn: the autonomy
   ladder with the marker on it, the blast-radius grid, the capability switches,
   the gates, the per-cluster acceptance criteria, and every unfilled section as
   a hole rather than a blank.

   Do not hand-write this file and do not paste its contents into the chat. It
   is around 180 KB; the point of generating it on disk is that it never enters
   the context window.

Report both paths. If the build command fails, say so and still hand over the
spec — the Markdown is the deliverable, the HTML is how a person understands it.

## 8. Say what to do next, exactly

The spec's **Start here** section carries the literal first message to paste
into the fresh session. Point at it rather than paraphrasing it: the paraphrase
is the failure mode — a builder told only "build this" will build everything at
once from whichever sections read most concretely, and the riskiest assumption
ends up tested last.

Fresh session, in the project directory. Fresh is the point: the spec is written
to be self-contained, and handing it to this session would hide any gap in it
behind the context of this conversation.

## 9. Then point at the other half of the loop

Once the thing is built, `/harness-eval` scores it against the same canvas this
spec was written against, so the gap between intended and delivered is
measurable rather than arguable.

```
   ┌──────────┐      ┌──────────┐      ┌──────────┐
   │  DESIGN  │─────▶│  BUILD   │─────▶│  ASSESS  │
   └──────────┘      └──────────┘      └─────┬────┘
        ▲                                    │
        └────────────────────────────────────┘
          the gap between intended and delivered
```

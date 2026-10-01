---
description: Guided design walkthrough for a new agentic pipeline, skill or harness — produces PIPELINE-SPEC.md, a single build brief a fresh Claude Code session can build from
argument-hint: "[what you want to build]"
---

Design the agentic pipeline described in the arguments: $ARGUMENTS

Use the `design-agentic-pipeline` skill and this plugin's design MCP tools
(`start_design`, `set_design_profile`, `record_design_decision`,
`record_open_decision`, `get_design`, `export_spec`, `list_designs`). Never
write the spec by hand — the bar and the acceptance criteria are derived from
the canvas, and a hand-written copy is a second source of truth that drifts.

0. Confirm the `agentic-harness-eval` MCP tools are reachable (e.g.
   `list_designs` returns, rather than erroring as an unknown tool). If they
   are NOT reachable, stop and tell the user plainly: "The agentic-harness-eval
   MCP server hasn't attached to this session yet — this happens right after
   installing or updating the plugin, since MCP servers only connect at session
   start. Restart Claude Code (or run `/mcp` to check), then run
   `/design-my-pipeline` again."

1. Call `list_designs`. If a design already exists for this thing, resume it
   rather than starting a second one; otherwise `start_design` with a short id
   and a real name (ask for whichever is missing).

2. Establish the profile conversationally and call `set_design_profile` —
   autonomy class, agency scope, consequence tier, and whether it uses tools,
   delegates to other agents, handles personal data or retrieves from a
   knowledge base. This is step 0 and nothing else can be recorded before it:
   the autonomy class sets the bar on all 8 gates and the returned `emphasis`
   map decides which dimensions are load-bearing for this system.

3. Reflect the bar and the load-bearing dimensions back as a diagram before
   going further — ASCII in a terminal, a rendered visual in the Claude app.
   This is where a misunderstanding gets caught.

4. Walk the sections, letting `emphasis` set the depth: `deep` gets real
   questions, `light` gets one, `confirm` means ask once whether the dimension
   applies at all and record the answer rather than assuming. Record each with
   `record_design_decision`. Sections 3 and 13 are derived and will be refused.

5. Any time the user defers a real choice, call `record_open_decision` rather
   than picking a sensible default. An open decision carrying their name is
   worth more than an assumption carrying ours.

6. Research live where being out of date would change the answer — MCP server
   selection, model IDs, auth models. Record what was found, where it came
   from, and the date. Never write "the latest model" into a spec.

7. Call `get_design`, show what is still missing, and offer to close the gaps.
   Then `export_spec` and write the Markdown to `PIPELINE-SPEC.md` in the
   user's working directory. If `complete` is false, say so plainly — do not
   present an unfinished spec as finished.

8. Tell the user to hand `PIPELINE-SPEC.md` to a **fresh** Claude Code session
   in the project directory. Fresh is the point: the spec is written to be
   self-contained, and handing it to this session would hide any gap in it
   behind the context of this conversation.

9. Then point at the other half of the loop: once the thing is built,
   `/harness-eval` scores it against the same canvas this spec was written
   against, so the gap between intended and delivered is measurable rather
   than arguable.

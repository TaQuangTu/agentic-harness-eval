---
description: Start (or resume) a PhoenixDX Agentic Solution Health Check — score an agentic app against the 23-dimension canvas
argument-hint: "[solution name] [version]"
---

Run the PhoenixDX Agentic Solution Health Check against the solution named in
the arguments: $ARGUMENTS

Use the `evaluate-agentic-maturity` skill and this plugin's MCP tools
(`list_canvas`, `start_run`, `record_score`, `record_finding`,
`list_findings`, `get_evaluation`, `export_markdown`, `list_runs`) — never
score from memory of the canvas.

0. Before anything else, confirm the `agentic-harness-eval` MCP tools are
   actually reachable (e.g. `list_runs` returns, rather than erroring as an
   unknown tool). If they are NOT reachable, stop immediately and tell the
   user plainly: "The agentic-harness-eval MCP server hasn't attached to
   this session yet — this happens right after installing or updating the
   plugin, since MCP servers only connect at session start. Restart Claude
   Code (or run `/mcp` to check/reconnect), then run `/harness-eval` again."
   Do not attempt to guess a solution name/version or proceed with the
   workflow below while the tools are unavailable — that produces the
   confusing "no solution name" symptom instead of the real cause.

1. Call `list_runs`. If a run already exists for this solution/version, resume
   it instead of starting a new one; otherwise call `start_run` with the
   solution name and version from the arguments (ask the user for whichever
   is missing).
2. Call `list_canvas` and hold its exact dimension/gate/ladder text as the
   scoring reference for this session.
3. Score the 8 gate dimensions first (ids 6, 8, 9, 12, 13, 14, 18, 20), then
   the remaining 15 — for each, ask the user or inspect the repo/access
   available for evidence, then call `record_score` with level, confidence,
   assessment mode, and a one-line evidence note. If evidence for a dimension
   genuinely isn't available, mark it Not assessed rather than guessing a
   low score. Apply the skill's depth probes for memory/state, retrieval and
   architecture while scoring dimensions 2, 3, 7, 11, 13 and 16, routing what
   they surface to the dimensions named in each block rather than parking it
   all on one. Settle applicability first — a deliberately stateless or
   retrieval-free design is not automatically L1.
4. For every dimension scoring below its target level, call `record_finding`
   with the Description/Note/Recommendation structure, severity, complexity,
   and the gate flag.
5. Call `get_evaluation` and present the gate status, cluster averages
   (reported separately, never blended into one score), and the suggested
   verdict.
6. Offer to call `export_markdown` for the full report once scoring is
   complete.
7. Then point the user at the next step, because scoring stops here and the
   client-facing deliverables are a separate job: `/health-check-artefacts`
   builds the Word report and the single-file HTML scroll story from this run
   record, using the `produce-health-check-artefacts` skill. Do not attempt to
   write those artefacts by hand from this command — both are generated from
   the run record so a number cannot be right in one and wrong in the other.

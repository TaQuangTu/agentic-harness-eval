# PhoenixDX Agentic Plugins marketplace

A Claude Code plugin marketplace hosting the `agentic-harness-eval` plugin —
scores any AI/agentic application against a 23-dimension, 4-cluster,
5-level maturity canvas (8 go-live gates) and returns structured, comparable
results via MCP tools, then turns that run record into the two client-facing
deliverables.

## Install

Inside Claude Code:

```
/plugin marketplace add Phoenix-DX/agentic-harness-eval
/plugin install agentic-harness-eval@phoenixdx-agentic-plugins
```

Requires `uv` on the machine running Claude Code (the plugin's MCP server
runs via `uv run --with mcp ...`, no manual `pip install` needed).

## Use

Two commands, in order.

```
/harness-eval [solution name] [version]      # score it
/health-check-artefacts [run record]         # build the deliverables
```

(fully-qualified forms also work: `/agentic-harness-eval:harness-eval`)

`/harness-eval` is the entry point — it starts/resumes a run and walks the
scoring workflow in a fixed order. Restart Claude Code (or run `/mcp`) after
installing before using it, since MCP servers only attach at session start.

`/health-check-artefacts` picks up where scoring stops and generates the Word
report and the single-file HTML scroll story from the finished run record.
Both artefacts are generated from that one source behind a consistency gate,
so a number cannot be right in one and wrong in the other; the build fails
rather than shipping a stale figure.

See `plugins/agentic-harness-eval/README.md` for the full tool list and data
format.

## Update

```
/plugin marketplace update phoenixdx-agentic-plugins
```

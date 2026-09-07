# PhoenixDX Agentic Plugins marketplace

A Claude Code plugin marketplace hosting the `agentic-harness-eval` plugin —
scores any AI/agentic application against a 23-dimension, 4-cluster,
5-level maturity canvas (8 go-live gates) and returns structured, comparable
results via MCP tools.

## Install

Inside Claude Code:

```
/plugin marketplace add Phoenix-DX/agentic-harness-eval
/plugin install agentic-harness-eval@phoenixdx-agentic-plugins
```

Requires `uv` on the machine running Claude Code (the plugin's MCP server
runs via `uv run --with mcp ...`, no manual `pip install` needed).

## Use

```
/agentic-harness-eval:evaluate-agentic-maturity
```

See `plugins/agentic-harness-eval/README.md` for the full tool list and data
format.

## Update

```
/plugin marketplace update phoenixdx-agentic-plugins
```

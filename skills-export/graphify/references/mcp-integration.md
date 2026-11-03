# Graphify MCP integration with Hermes

## Purpose
Connect graphify's `--mcp` mode to Hermes as a local MCP stdio server so agents can query the code knowledge graph without network calls.

## Why
- Code never leaves the machine — graphify reads local files only
- MCP stdio transport, no HTTP port to manage
- Hermes can call `query_graph`, `trace_impact`, `find_tests`, `triage_prs` through the MCP client

## Setup

### 1. Install graphifyy (if not already)
```bash
uv tool install graphifyy
# or upgrade
uv tool install --upgrade graphifyy
```
Installs both `graphify` and `graphify-mcp` commands.

### 2. Build the graph first
MCP mode queries an existing graph — it does not build one:
```bash
graphify update <project-path>
```
Produces `graphify-out/graph.json`, `graphify-out/GRAPH_REPORT.md`, `graphify-out/graph.html`.

### 3. Start MCP server
```bash
graphify <project-path> --mcp
```
Starts a stdio MCP server exposing 10 tools: `query_graph`, `trace_impact`, `find_tests`, `triage_prs`, and 6 more.

### 4. Connect to Hermes
Add as a local MCP server via `manage_connections`:
```bash
manage_connections --action install --name graphify-mcp --mcp true
```
Agents call graphify tools through Hermes's MCP client. No token, no API key, no network.

## Usage notes

- Always build with `--update` for incremental rebuilds on large projects (avoids full re-extraction)
- A graph with >5000 nodes aggregates to community view in HTML — warn before opening
- The MCP server reads `graphify-out/graph.json`; if missing, rebuild first
- MCP server is per-project; different project path needs a separate server instance
- If `graphify-out/graph.json` is deleted, MCP queries fail until `--update` re-run

## Pitfalls

- `graphify --mcp` without a built graph returns nothing — build first
- MCP server is per-project; a different project path needs a separate instance
- If `graphify-out/graph.json` is deleted, MCP queries fail until `--update` is re-run
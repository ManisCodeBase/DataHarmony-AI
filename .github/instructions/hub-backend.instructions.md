---
description: "Use when writing or reviewing hub-backend code — LangGraph agent graph, MCPClientPool, report generation, SSE streaming, or PDF output."
applyTo: "apps/hub-backend/**"
---

# Hub Backend Development Standards

Applies to all code in `apps/hub-backend/`.

## LangGraph Agent Graph

The graph has exactly three agent nodes: `data_gathering` → `analysis` → `report_compiler`.

```python
# graph/graph_builder.py — node naming convention
graph.add_node("data_gathering", data_gathering_agent)
graph.add_node("analysis", analysis_agent)
graph.add_node("report_compiler", report_compiler_agent)
```

### Router Logic — Short-Circuit Rule

The `route_after_analysis` function MUST short-circuit to `report_compiler` when all operations succeeded. Prevents GPT-4o over-zealous retry loops:

```python
def route_after_analysis(state: GraphState) -> str:
    operation_statuses = state.get("operation_statuses", [])
    # Short-circuit: if all tools succeeded, skip retry loop
    if operation_statuses and all(op["success"] for op in operation_statuses):
        return "report_compiler"
    # ... LLM validation only for actual failures
```

## MCPClientPool

The pool connects to all 5 MCP servers and provides unified tool dispatch:

```python
# mcp_clients/pool.py
pool = MCPClientPool()
await pool.initialize()          # connects local (stdio) + 4 SSE servers
await pool.re_initialize()       # reconnects all servers (used by /api/health/refresh)
tools = await pool.list_tools()  # returns all available tools
result = await pool.call_tool("salesforce__list_accounts", {})
```

## Report Generation

- Use `xhtml2pdf` for PDF — NOT WeasyPrint (no GTK3 on Windows)
- Jinja2 template environment MUST have `autoescape=False` (content is already-rendered HTML)
- MCP content-block format `[{"type": "text", "text": "..."}]` must be detected and unwrapped in `_format_result()`

```python
# report/pdf_generator.py
from xhtml2pdf import pisa
env = Environment(loader=FileSystemLoader(...), autoescape=False)
```

## SSE Streaming Events

Event sequence for a successful chat request:
```
node_start: ingest
node_end: ingest
node_end: data_gathering    ← includes tool_result payload
node_end: analysis
node_end: report_compiler
report_ready: {download_url: "/api/reports/{id}/download"}
agent_message: "..."
```

All events use `text/event-stream` format: `data: {json}\n\n`

## Environment Variables

Required in `apps/hub-backend/.env`:
```
OPENAI_API_KEY=sk-proj-...
SALESFORCE_MCP_URL=http://localhost:4000/sse
SAP_MCP_URL=http://localhost:4001/sse
WORKDAY_MCP_URL=http://localhost:4002/sse
JIRA_MCP_URL=http://localhost:4003/sse
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/mcp_demo
```

## API Route Naming

All routes use `/api/` prefix:
- `POST /api/chat` — SSE stream for agent execution
- `GET /api/health` — health + MCP server status
- `POST /api/health/refresh` — force MCP re-probe
- `GET /api/reports` — list saved reports
- `GET /api/reports/{id}/download` — download PDF

## Prohibited

- ❌ Direct HTTP calls to enterprise backends (Salesforce/SAP/Workday/Jira) — always through MCP
- ❌ Synchronous DB access
- ❌ WeasyPrint
- ❌ `ctx.meta` in agent code
- ❌ `autoescape=True` in PDF Jinja2 environment

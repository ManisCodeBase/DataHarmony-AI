# MCP Servers — Feature 003

Five FastMCP 2.x servers that bridge the LangGraph Hub to enterprise FastAPI backends.

## Architecture

```
LangGraph Hub
 ├─ Local Server    (Stdio)       → company-backend   :8000
 ├─ Salesforce MCP (SSE :8010)   → salesforce-backend :8001
 ├─ SAP MCP        (SSE :8011)   → sap-backend        :8002
 ├─ Workday MCP    (SSE :8012)   → workday-backend    :8003
 └─ Jira MCP       (SSE :8013)   → jira-backend       :8004
```

## Tool Inventory (32 total)

| Server      | Tools | Port  |
|-------------|-------|-------|
| local       | 5     | stdio |
| salesforce  | 7     | 8010  |
| sap         | 7     | 8011  |
| workday     | 6     | 8012  |
| jira        | 7     | 8013  |

## Running Locally

Each SSE server can be started with:

```bash
# From project root — PYTHONPATH must include the root
set PYTHONPATH=%CD%
python -m mcp_servers.salesforce.server   # port 8010
python -m mcp_servers.sap.server          # port 8011
python -m mcp_servers.workday.server      # port 8012
python -m mcp_servers.jira.server         # port 8013
```

The Local (Stdio) server is spawned by the Hub automatically. To test it standalone:

```bash
set MCP_TRANSPORT=stdio
python -m mcp_servers.local.server
```

## Running Tests

```bash
# Install test dependencies first
pip install pytest pytest-asyncio respx fastmcp httpx opentelemetry-api opentelemetry-sdk

# Run all MCP server contract tests
pytest mcp_servers/ -v
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `MCP_PORT` | server-specific | Override SSE listen port |
| `API_URL` | `http://localhost:800X` | Backend FastAPI URL |
| `OTEL_ENDPOINT` | `http://localhost:4317` | OTel collector gRPC endpoint |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | — | Azure Monitor (optional) |

## Error Schema

All tool errors are raised as FastMCP `ToolError` with:

```python
ToolError(
    error="<human-readable message>",
    code="<HTTP status | TIMEOUT | INTERNAL>",
    tool="<system>__<action>",
    details={...}
)
```

## Trace Propagation

Traceparent flows: Hub → `params._meta.traceparent` → MCP tool → `traceparent` header → FastAPI backend.

## Prerequisites

- `apps/company-backend/` must be implemented (Feature 002) for the Local server to resolve real data.
- All other backends (`salesforce-backend`, `sap-backend`, `workday-backend`, `jira-backend`) are in `apps/`.

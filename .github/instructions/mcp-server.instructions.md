---
description: "Use when writing or reviewing MCP server tools, FastMCP server setup, or MCP client pool code. Covers FastMCP 3.4.2 patterns, context access, return type requirements, and the _carrier() helper."
applyTo: "mcp_servers/**"
---

# MCP Server Development Standards

These rules apply to all code in `mcp_servers/*/`.

## FastMCP 3.4.2 Tool Patterns

### Context Access — CRITICAL

FastMCP 3.4.2 moved `meta` from `Context` to `Context.request_context.meta`. Always use the `_carrier()` helper:

```python
from mcp.server.fastmcp import Context

def _carrier(ctx: Context) -> dict:
    """Extract W3C traceparent from MCP request context for OpenTelemetry propagation."""
    try:
        rc = ctx.request_context
        if rc and rc.meta:
            return rc.meta.model_dump(exclude_none=True)
    except Exception:
        pass
    return {}
```

### List Tool Return Types

Backend endpoints return `{"items": [...], "total": N, "page": 1, "pages": N}`. FastMCP validates return types strictly. When a tool is annotated `-> list`, unwrap the response:

```python
@mcp.tool()
async def list_accounts(ctx: Context) -> list:
    result = await client.get("/api/accounts")
    return result.get("items", result) if isinstance(result, dict) else result
```

## Tool Registration Template

```python
@mcp.tool()
async def tool_name(
    ctx: Context,
    param: str,
) -> dict:
    """Clear description of what this tool does and what it returns."""
    carrier = _carrier(ctx)
    # ... implementation
```

## Server Setup (SSE mode)

```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP(
    name="service-name",
    version="1.0.0",
)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(mcp.get_asgi_app(), host="0.0.0.0", port=int(os.getenv("MCP_PORT", "8010")))
```

## Tool Naming Convention

Tools are namespaced as `{service}__{action}` when exposed through MCPClientPool:
- `salesforce__list_accounts`
- `sap__get_material`
- `workday__list_employees`
- `jira__create_issue`
- `local__get_company_info`

## Startup & Restart

- MCP servers do NOT auto-reload on file changes
- After any change to `tools.py`, stop and restart the affected server manually
- The local MCP server is spawned as a stdio subprocess by hub-backend — do NOT start it manually

## Prohibited

- ❌ `ctx.meta` — use `_carrier(ctx)`
- ❌ Returning a `dict` when tool is annotated `-> list`
- ❌ Direct database access from MCP server (call the enterprise backend API instead)
- ❌ Combining multiple enterprise systems into one MCP server

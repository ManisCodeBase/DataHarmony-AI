# MCP Servers - Technical Plan

**Feature ID:** 003-mcp-servers  
**Spec Reference:** [spec.md](./spec.md)  
**Status:** [PLAN]  
**Created:** 2026-06-20  
**Updated:** 2026-06-21 (Revised post-clarification 2026-06-21)

---

## 1. Constitution Compliance Check

- [x] Architecture principles followed (1-to-1 MCP mapping per system)
- [x] Code quality standards will be met (type hints for all tool parameters)
- [x] Testing requirements understood (contract tests for tool interfaces)
- [x] Observability standards included (OTel spans for every tool)
- [x] Security constraints addressed (input validation via Pydantic)

---

## 2. Technical Overview

### 2.1 Solution Summary
Build 5 FastMCP 2.x servers that act as protocol bridges between the Hub and the enterprise applications. Each server exposes typed tools that proxy CRUD operations to the corresponding FastAPI backend. The Local server (Stdio) calls a dedicated `company-backend` FastAPI service — it does **not** access the database directly.

### 2.2 Architecture Diagram

```mermaid
flowchart TB
    subgraph Hub [LangGraph Hub]
        host[MCP Host]
        c1[Client 1 Stdio]
        c2[Client 2 SSE]
        c3[Client 3 SSE]
        c4[Client 4 SSE]
        c5[Client 5 SSE]
    end

    subgraph MCPServers [MCP Servers]
        s1[Local Server<br/>Stdio Transport]
        s2[Salesforce Server<br/>SSE :8010]
        s3[SAP Server<br/>SSE :8011]
        s4[Workday Server<br/>SSE :8012]
        s5[Jira Server<br/>SSE :8013]
    end

    subgraph Backends [FastAPI Backends]
        companyAPI[Company API :8000]
        sfAPI[Salesforce API :8001]
        sapAPI[SAP API :8002]
        wdAPI[Workday API :8003]
        jiraAPI[Jira API :8004]
    end

    subgraph DBs [PostgreSQL Schemas]
        companyDB[(company schema)]
        sfDB[(salesforce schema)]
        sapDB[(sap schema)]
        wdDB[(workday schema)]
        jiraDB[(jira schema)]
    end

    host --> c1 --> s1 --> companyAPI --> companyDB
    host --> c2 --> s2 --> sfAPI --> sfDB
    host --> c3 --> s3 --> sapAPI --> sapDB
    host --> c4 --> s4 --> wdAPI --> wdDB
    host --> c5 --> s5 --> jiraAPI --> jiraDB
```

---

## 3. Technology Stack

| Component | Technology | Version | Purpose |
|-----------|------------|---------|---------|
| MCP Framework | FastMCP | ≥2.0 | Tool definitions, transport handling |
| HTTP Client | httpx | ≥0.27 | Async API calls to FastAPI backends |
| Validation | Pydantic | ≥2.7 | Input schemas (auto via FastMCP) |
| Settings | Pydantic Settings | ≥2.0 | Environment-based configuration |
| Observability | OpenTelemetry SDK | latest | Tracing + span creation |
| OTel Propagation | opentelemetry-propagator-b3 / w3c | latest | W3C traceparent via `params._meta` |

---

## 4. Server Structure (Shared Pattern)

```
mcp_servers/{system}/
├── server.py           ← FastMCP 2.x app + transport config
├── tools.py            ← @mcp.tool() implementations
├── client.py           ← httpx wrapper with OTel context extraction + injection
├── settings.py         ← Pydantic settings (env vars)
├── Dockerfile          ← SSE servers only (not Local)
├── requirements.txt
└── tests/
    ├── test_tools.py       ← contract tests (mock httpx)
    ├── test_client.py      ← unit tests for HTTP wrapper
    └── integration/
        └── test_integration.py  ← live backend tests
```

---

## 5. Component Design

### 5.1 Server Entry Point (`server.py`)

FastMCP 2.x uses a `FastMCP` instance directly; tools are registered via decorator on the same instance. SSE transport is started with `mcp.run()`.

```python
import os
from fastmcp import FastMCP
from .tools import register_tools
from .settings import Settings
from shared.otel.setup import init_telemetry

settings = Settings()
init_telemetry("{system}-mcp-server")

mcp = FastMCP(name="{system}-mcp-server")
register_tools(mcp)

if __name__ == "__main__":
    # Local server: transport="stdio" (no port needed)
    # SSE servers:  transport="sse", host/port from env
    transport = os.getenv("MCP_TRANSPORT", "sse")
    if transport == "stdio":
        mcp.run(transport="stdio")
    else:
        mcp.run(
            transport="sse",
            host="0.0.0.0",
            port=int(os.getenv("MCP_PORT", "8080")),
        )
```

### 5.2 HTTP Client Wrapper (`client.py`)

The client accepts a `context_carrier` dict extracted from `params._meta`, restores the OTel context, then injects it into outgoing `traceparent` / `tracestate` headers.

```python
import httpx
from opentelemetry import context as otel_context
from opentelemetry.propagate import extract, inject

async def api_get(
    base_url: str,
    path: str,
    context_carrier: dict | None = None,
) -> dict:
    """GET helper that propagates W3C trace context from MCP _meta."""
    ctx = extract(context_carrier or {})
    token = otel_context.attach(ctx)
    try:
        headers: dict[str, str] = {}
        inject(headers)                        # writes traceparent + tracestate
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(f"{base_url}{path}", headers=headers)
            resp.raise_for_status()
            return resp.json()
    finally:
        otel_context.detach(token)

async def api_post(
    base_url: str,
    path: str,
    payload: dict,
    context_carrier: dict | None = None,
) -> dict:
    """POST helper with trace propagation."""
    ctx = extract(context_carrier or {})
    token = otel_context.attach(ctx)
    try:
        headers: dict[str, str] = {}
        inject(headers)
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(f"{base_url}{path}", json=payload, headers=headers)
            resp.raise_for_status()
            return resp.json()
    finally:
        otel_context.detach(token)

async def api_patch(
    base_url: str,
    path: str,
    payload: dict,
    context_carrier: dict | None = None,
) -> dict:
    """PATCH helper with trace propagation."""
    ctx = extract(context_carrier or {})
    token = otel_context.attach(ctx)
    try:
        headers: dict[str, str] = {}
        inject(headers)
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.patch(f"{base_url}{path}", json=payload, headers=headers)
            resp.raise_for_status()
            return resp.json()
    finally:
        otel_context.detach(token)
```

### 5.3 Tool Implementation Pattern (`tools.py`)

Tools extract `_meta` from the FastMCP 2.x `Context` object, create an OTel span, and raise a structured `ToolError` on failure.

```python
from opentelemetry import trace
from fastmcp import FastMCP, Context
from fastmcp.exceptions import ToolError
from .client import api_get, api_post
from .settings import Settings

tracer = trace.get_tracer("{system}-mcp-server")
settings = Settings()


def register_tools(mcp: FastMCP) -> None:

    @mcp.tool()
    async def {system}__get_{resource}(
        {resource}_id: str,
        ctx: Context,
    ) -> dict:
        """Retrieve a {resource} by ID."""
        carrier: dict = ctx.meta or {}        # params._meta from Hub
        with tracer.start_as_current_span(
            "mcp.tool.{system}__get_{resource}"
        ) as span:
            span.set_attribute("mcp.tool.name", "{system}__get_{resource}")
            span.set_attribute("mcp.{resource}.id", {resource}_id)
            try:
                result = await api_get(
                    settings.api_url,
                    f"/api/{resources}/{resource_id}",
                    context_carrier=carrier,
                )
                span.set_attribute("mcp.tool.success", True)
                return result
            except Exception as exc:
                span.set_attribute("mcp.tool.success", False)
                span.record_exception(exc)
                raise ToolError(
                    error=str(exc),
                    code=getattr(getattr(exc, "response", None), "status_code", "UNKNOWN"),
                    tool="{system}__get_{resource}",
                    details={},
                ) from exc

    @mcp.tool()
    async def {system}__ping(ctx: Context) -> dict:
        """Health check — returns system status."""
        return {"status": "ok", "system": "{system}"}
```

### 5.4 Settings Pattern (`settings.py`)

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    api_url: str = "http://localhost:800X"   # override per server
    otel_endpoint: str = "http://localhost:4317"
    log_level: str = "INFO"
```

---

## 6. Transport Configuration

### 6.1 Stdio Transport (Local Server)

- Spawned as a long-lived subprocess by the Hub backend
- Static configuration (API URL, OTel endpoint) via environment variables at spawn time
- **Traceparent per invocation**: extracted from `params._meta` in each JSON-RPC tool call (W3C standard — `_meta.traceparent` + `_meta.tracestate`). No `TRACEPARENT` env var needed.
- `MCP_TRANSPORT=stdio` triggers `mcp.run(transport="stdio")`

### 6.2 SSE Transport (Remote Servers)

| Server | Port | Subdomain |
|--------|------|-----------|
| Salesforce | 8010 | mcp-salesforce.manibuildsai.com |
| SAP | 8011 | mcp-sap.manibuildsai.com |
| Workday | 8012 | mcp-workday.manibuildsai.com |
| Jira | 8013 | mcp-jira.manibuildsai.com |

- CORS must be explicitly configured per environment (no `allow_origins=["*"]` in production)
- Traceparent is also propagated via `params._meta` for SSE connections

---

## 7. Error Handling Strategy

All errors are raised as FastMCP 2.x `ToolError` with a structured payload so the Hub receives a machine-readable error response via JSON-RPC.

### 7.1 Error Schema

```python
raise ToolError(
    error="<human-readable message>",
    code="<HTTP status code or error type string>",   # e.g. "404", "TIMEOUT"
    tool="<fully-qualified tool name>",               # e.g. "sap__get_inventory"
    details={"<key>": "<value>"},                     # optional extra context
)
```

### 7.2 Error Classification

| Source | Action |
|--------|--------|
| Invalid input (pre-call) | `raise ValueError(...)` — FastMCP 2.x converts to `ToolError` automatically |
| 4xx from FastAPI backend | Catch `httpx.HTTPStatusError`, raise `ToolError` with `code=str(exc.response.status_code)` |
| 5xx / timeout | Catch `httpx.HTTPStatusError` / `httpx.TimeoutException`, raise `ToolError` with `code="5XX"` or `"TIMEOUT"` — **no retry** |
| Unexpected exception | Catch `Exception`, record OTel span exception, raise `ToolError` with `code="INTERNAL"` |

### 7.3 No Retry Policy

MCP servers **do not retry**. Fail-fast and surface the error to the Hub. The Hub's LangGraph agent decides whether and how to retry.

---

## 8. Testing Strategy

### 8.1 Test Layout (Collocated)

```
mcp_servers/{system}/tests/
├── test_tools.py           ← contract tests (httpx mocked)
├── test_client.py          ← unit tests for trace propagation helpers
└── integration/
    └── test_integration.py ← tool calls against live FastAPI backends
```

### 8.2 Contract Tests (`test_tools.py`)

- Mock `httpx.AsyncClient` with `pytest-httpx` or `respx`
- Assert each tool returns the expected JSON structure
- Assert `ToolError` is raised for 4xx/5xx backend responses
- Assert `_meta` traceparent is forwarded as `traceparent` header in outgoing request

```python
async def test_sap__get_inventory_success(respx_mock):
    respx_mock.get("http://localhost:8002/api/inventory/ITEM-001").mock(
        return_value=httpx.Response(200, json={"id": "ITEM-001", "qty": 50})
    )
    result = await sap__get_inventory(
        item_id="ITEM-001",
        ctx=MockContext(meta={"traceparent": "00-abc-def-01"}),
    )
    assert result["id"] == "ITEM-001"
```

### 8.3 Integration Tests (`integration/test_integration.py`)

- Require running FastAPI backends (`pytest.mark.integration`)
- Verify end-to-end: tool call → FastAPI → PostgreSQL → response
- Verify `traceparent` header arrives at FastAPI (check OTel spans or response header echo)

### 8.4 Coverage Target

≥ 80% line coverage on `tools.py` and `client.py` per server (constitution §1.3).

---

## 9. Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| API timeout | Medium | Medium | 30s `httpx` timeout; Hub agent handles retry |
| Schema mismatch between MCP tool and FastAPI response | Low | High | Contract tests with fixture payloads |
| Trace loss (missing `_meta` from Hub) | Low | Medium | Default to empty carrier (no-op trace); log warning |
| FastMCP 2.x API breaking changes | Low | Medium | Pin exact version in `requirements.txt` |
| `company-backend` not implemented in Phase 2 | Medium | High | Local MCP server tasks gate on `company-backend` readiness |

---

## Plan Review Checklist

- [x] Plan aligns with project constitution
- [x] All spec requirements addressed (incl. 8 clarifications from CL-001–CL-008)
- [x] Architecture diagram corrected (Local server via `company-backend`)
- [x] FastMCP 2.x API patterns used throughout
- [x] `params._meta` trace propagation documented
- [x] Structured `ToolError` schema defined
- [x] No retry at MCP layer — fail-fast policy
- [x] Tool catalog updated to 32 tools (27 domain + 5 ping)
- [x] Test layout defined (collocated, ≥80% coverage target)
- [x] Risk table updated (removed stale "retry logic" mitigation)

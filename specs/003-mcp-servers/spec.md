# MCP Servers - Specification

**Feature ID:** 003-mcp-servers  
**Status:** [DONE]  
**Created:** 2026-06-20  
**Updated:** 2026-07-06

---

## 1. Overview

### 1.1 Purpose
Build five FastMCP servers — one per enterprise system — that expose typed tools enabling the LangGraph Hub to perform CRUD operations across all simulated applications without direct database or API coupling.

### 1.2 Background
MCP Servers are the **protocol bridges** between the LangGraph orchestration layer and the individual enterprise applications. Each server owns the tool contract for exactly one system, enabling clean namespace isolation, independent versioning, and centralized observability.

### 1.3 Goals
- Create 5 dedicated MCP servers (1 Stdio + 4 SSE)
- Expose typed tools for CRUD operations per system (32 tools total incl. ping)
- Implement OpenTelemetry trace propagation via `ctx.request_context.meta` using `_carrier()` helper
- Enable tool discovery via `list_tools()`
- Provide structured error handling with detailed JSON error schema

### 1.4 Non-Goals
- Authentication between MCP server and FastAPI backend (same VNet/localhost)
- MCP servers calling databases directly (always via FastAPI)
- Complex business logic (servers are thin proxies)

---

## 2. User Stories

### US-003-01: Local MCP Server (Stdio)
**As a** Hub backend  
**I want** a Stdio MCP server for local company data  
**So that** I can access on-premise employee directory and cost centers

#### Acceptance Criteria
- [x] Server spawnable as subprocess by Hub
- [x] 5 tools: `local__get_employee`, `local__get_cost_center`, `local__get_org_chart`, `local__list_internal_projects`, `local__ping`
- [x] Traceparent propagated via `ctx.request_context.meta` (`_carrier()` helper)
- [x] Tools return structured JSON responses

### US-003-02: Salesforce MCP Server (SSE)
**As a** Hub backend  
**I want** an SSE MCP server for Salesforce operations  
**So that** I can perform CRM CRUD via the MCP protocol

#### Acceptance Criteria
- [x] Server runs on port 8010 with SSE transport
- [x] 7 tools: `list_accounts`, `get_account`, `create_account`, `update_opportunity`, `list_opportunities`, `log_activity`, `ping`
- [x] All tools prefixed with `salesforce__`
- [x] Traceparent extracted from `ctx.request_context.meta` and injected into outgoing httpx calls

### US-003-03: SAP MCP Server (SSE)
**As a** Hub backend  
**I want** an SSE MCP server for SAP operations  
**So that** I can perform ERP CRUD via the MCP protocol

#### Acceptance Criteria
- [x] Server runs on port 8011 with SSE transport
- [x] 7 tools: `get_inventory`, `list_materials`, `create_purchase_order`, `update_inventory`, `list_vendors`, `get_cost_center_spend`, `ping`
- [x] All tools prefixed with `sap__`
- [x] OTel spans created for each tool call

### US-003-04: Workday MCP Server (SSE)
**As a** Hub backend  
**I want** an SSE MCP server for Workday operations  
**So that** I can perform HCM CRUD via the MCP protocol

#### Acceptance Criteria
- [x] Server runs on port 8012 with SSE transport
- [x] 6 tools: `get_employee`, `list_employees`, `create_leave_request`, `update_employee`, `get_payroll_summary`, `ping`
- [x] All tools prefixed with `workday__`
- [x] Error responses follow structured format (`ToolError` with `code`, `tool`, `details`)

### US-003-05: Jira MCP Server (SSE)
**As a** Hub backend  
**I want** an SSE MCP server for Jira operations  
**So that** I can perform ticketing CRUD via the MCP protocol

#### Acceptance Criteria
- [x] Server runs on port 8013 with SSE transport
- [x] 7 tools: `list_issues`, `get_issue`, `create_issue`, `update_issue_status`, `list_sprints`, `add_comment`, `ping`
- [x] All tools prefixed with `jira__`
- [x] Tools handle missing resources gracefully

---

## 3. Functional Requirements

### 3.1 Server Requirements

| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-001 | FastMCP 3.x tool definitions with type annotations | Must | auto JSON Schema; installed: FastMCP 3.4.3 |
| FR-002 | Input validation via Pydantic | Must | automatic via FastMCP |
| FR-003 | OTel span wrapping for every tool call | Must | trace propagation |
| FR-004 | Traceparent extracted from `ctx.request_context.meta` via `_carrier()` helper and injected into outgoing httpx calls | Must | W3C trace context; FastMCP ≥2.x moved `meta` from `Context.meta` to `Context.request_context.meta` |
| FR-005 | Structured error responses | Must | schema: `{"error": str, "code": str, "tool": str, "details": dict}` |
| FR-006 | Ping/health tool per server | Must | `{system}__ping`; **included** in tool catalog (total: 32 tools) |
| FR-007 | No retry on transient failures | Must | fail-fast; Hub/agent is responsible for retry decisions |
| FR-008 | Tool return payload follows JSON-RPC 2.0 | Must | wrapped in `result.content` or `result.structuredContent` |

### 3.2 Tool Naming Convention

| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-009 | Pattern: `{system}__{verb}_{noun}` | Must | double underscore separator |
| FR-010 | System names: local, salesforce, sap, workday, jira | Must | lowercase |
| FR-011 | Verbs: list, get, create, update, delete, ping | Must | standard CRUD + ping |

---

## 4. Non-Functional Requirements

| ID | Category | Requirement |
|----|----------|-------------|
| NFR-001 | Performance | Tool call < 2 seconds for simple operations |
| NFR-002 | Observability | All tool calls create OTel spans |
| NFR-003 | Reliability | Timeout handling with 30s default |
| NFR-004 | Scalability | SSE servers deployable as Container Apps |

---

## 5. Dependencies

### 5.1 Depends On
- 001-architecture (MCP server patterns, conventions)
- 002-simulated-products (FastAPI backends to call, **including `company-backend` for Local server**)

### 5.2 Depended By
- 004-agentic-hub (Hub connects to these MCP servers)
- 005-azure-deployment (deploys SSE servers)

---

## 6. MCP Tool Catalog

### Local Server (5 tools)
| Tool | Operation | Target |
|------|-----------|--------|
| `local__get_employee` | Read | company.employees_dir |
| `local__get_cost_center` | Read | company.cost_centers |
| `local__get_org_chart` | Read | company.org_chart |
| `local__list_internal_projects` | Read | company.internal_projects |
| `local__ping` | Health | — |

### Salesforce Server (7 tools)
| Tool | Operation | Target |
|------|-----------|--------|
| `salesforce__list_accounts` | Read | salesforce.accounts |
| `salesforce__get_account` | Read | salesforce.accounts |
| `salesforce__create_account` | Create | salesforce.accounts |
| `salesforce__update_opportunity` | Update | salesforce.opportunities |
| `salesforce__list_opportunities` | Read | salesforce.opportunities |
| `salesforce__log_activity` | Create | salesforce.activities |
| `salesforce__ping` | Health | — |

### SAP Server (7 tools)
| Tool | Operation | Target |
|------|-----------|--------|
| `sap__get_inventory` | Read | sap.inventory |
| `sap__list_materials` | Read | sap.materials |
| `sap__create_purchase_order` | Create | sap.purchase_orders |
| `sap__update_inventory` | Update | sap.inventory |
| `sap__list_vendors` | Read | sap.vendors |
| `sap__get_cost_center_spend` | Read | sap.cost_centers |
| `sap__ping` | Health | — |

### Workday Server (6 tools)
| Tool | Operation | Target |
|------|-----------|--------|
| `workday__get_employee` | Read | workday.employees |
| `workday__list_employees` | Read | workday.employees |
| `workday__create_leave_request` | Create | workday.leave_requests |
| `workday__update_employee` | Update | workday.employees |
| `workday__get_payroll_summary` | Read | workday.payroll_records |
| `workday__ping` | Health | — |

### Jira Server (7 tools)
| Tool | Operation | Target |
|------|-----------|--------|
| `jira__list_issues` | Read | jira.issues |
| `jira__get_issue` | Read | jira.issues |
| `jira__create_issue` | Create | jira.issues |
| `jira__update_issue_status` | Update | jira.issues |
| `jira__list_sprints` | Read | jira.sprints |
| `jira__add_comment` | Create | jira.comments |
| `jira__ping` | Health | — |

---

## 7. Out of Scope

- Authentication between MCP and FastAPI
- Complex business logic in MCP servers
- Database connections in MCP servers
- WebSocket transport (SSE only)

---

## Review & Acceptance Checklist

- [x] All user stories have clear acceptance criteria
- [x] Requirements are testable and measurable
- [x] Dependencies are identified and documented
- [x] Non-functional requirements are specified
- [x] Tool catalog is complete (32 tools total: 27 domain + 5 ping)

---

## 8. Clarifications

**Session Date:** 2026-06-21

---

### CL-001 — Local MCP Server Data Access

**Q:** The spec Non-Goal states "MCP servers never call databases directly", yet the architecture diagram showed `Local Server → localDB` directly. Which pattern applies?

**A:** Via a dedicated `company-backend` FastAPI service (consistent with the Non-Goal). A sixth FastAPI backend must be added to `apps/company-backend/` as part of feature 002 (or as a prerequisite task in 003). The Local MCP server calls `company-backend` over HTTP exactly as the other MCP servers call their respective backends.

**Impact:** `specs/002-simulated-products/spec.md` must be updated to include a `company-backend` service. The architecture diagram in `plan.md` should be corrected to `s1 → companyAPI → localDB`.

---

### CL-002 — Traceparent Propagation for Stdio Transport

**Q:** Environment variables are set at process startup, not per-invocation. How does the Local Stdio server receive trace context per tool call?

**A:** Use the MCP `params._meta` protocol standard. When an OTel-instrumented Hub triggers a tool call, it injects W3C trace context into `params._meta`. The JSON-RPC payload contains:

```json
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "id": 42,
  "params": {
    "name": "local__get_employee",
    "arguments": { "employee_id": "E001" },
    "_meta": {
      "traceparent": "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01",
      "tracestate": "rojo=00f067aa0ba902b7"
    }
  }
}
```

Each tool handler must extract `_meta.traceparent` and `_meta.tracestate`, restore the trace context via `opentelemetry.propagate.extract()`, then inject it into outgoing httpx calls. This applies equally to SSE servers (via HTTP headers, not `_meta`).

**Impact:** Update FR-004. The `client.py` wrapper must accept an optional `context_carrier` dict and call `propagate.extract(carrier)` before `propagate.inject(headers)`.

---

### CL-003 — FastMCP Version Target

**Q:** The plan specified `FastMCP ≥0.9` which spans multiple breaking-change versions.

**A:** Target **FastMCP 2.x** (latest stable). The decorator syntax and `mcp.run()` signature differ from 0.x/1.x. All code examples in `plan.md` must be updated to the 2.x API surface.

**Impact:** Update `plan.md` code examples. Use `from fastmcp import FastMCP` with 2.x patterns.

---

### CL-004 — Ping/Health Tools

**Q:** FR-006 required a `{system}__ping` tool per server but the Section 6 Tool Catalog omitted them, claiming 27 tools total.

**A:** Add ping tools to all 5 servers. New total is **32 tools** (27 domain + 5 ping). Ping tools are required (`Must` priority), not `Should`. The catalog in Section 6 has been updated.

**Impact:** FR-006 elevated from `Should` to `Must`. Tool counts updated throughout. Each ping tool returns `{"status": "ok", "system": "{system}"}`.

---

### CL-005 — Structured Error Response Schema

**Q:** FR-005 specified "structured error responses" with no defined schema.

**A:** Error responses follow this JSON schema:

```json
{
  "error": "<human-readable message>",
  "code": "<HTTP status code or error type string>",
  "tool": "<fully-qualified tool name, e.g. sap__get_inventory>",
  "details": { "<optional extra context>": "..." }
}
```

This object is raised as a `ToolError` (or equivalent FastMCP 2.x mechanism) so FastMCP converts it into a proper MCP error response.

---

### CL-006 — Tool Return Payload Format

**Q:** Should tools return raw FastAPI JSON, a custom envelope, or typed Pydantic models?

**A:** Follow the **JSON-RPC 2.0 standard** — tool results are wrapped by FastMCP inside `result.content` (text/JSON) or `result.structuredContent`. Tool implementations should `return` a plain Python `dict` (raw passthrough of the FastAPI response); FastMCP 2.x handles the JSON-RPC wrapping automatically. Do not add a custom envelope.

---

### CL-007 — Retry Policy

**Q:** Risk mitigation mentioned retry logic but no requirement existed.

**A:** **No retry at the MCP server layer.** Tools fail fast on HTTP errors (4xx/5xx) or timeouts. The Hub/LangGraph agent is responsible for retry decisions. The 30-second `httpx` timeout from NFR-003 stands.

---

### CL-008 — Test File Location

**Q:** No test location was specified in the plan.

**A:** Tests are **collocated** with each server:

```
mcp_servers/{system}/
└── tests/
    ├── test_tools.py    ← contract tests (mock httpx)
    └── test_client.py   ← unit tests for HTTP client wrapper
```

Integration tests (against live FastAPI backends) live in:

```
mcp_servers/{system}/tests/integration/
└── test_integration.py
```

# MCP Servers - Task Breakdown

**Feature ID:** 003-mcp-servers  
**Spec Reference:** [spec.md](./spec.md)  
**Plan Reference:** [plan.md](./plan.md)  
**Status:** [DONE]  
**Created:** 2026-06-20  
**Updated:** 2026-06-21 (Implemented)

---

## Task Legend

- `[x]` - Not started
- `[~]` - In progress
- `[x]` - Completed
- `[P]` - Can run in parallel with adjacent `[P]` tasks

---

## Prerequisites

> **BLOCKER:** The Local MCP server depends on `apps/company-backend/` which must be implemented in feature 002-simulated-products (or added as T000 here). All 5 MCP servers call FastAPI backends — none access the database directly.

---

## Shared Infrastructure (Wave 0)

#### T000: Create Shared HTTP Client Module
- **File(s):** `shared/mcp_client/client.py`, `shared/mcp_client/__init__.py`
- **Description:** Create reusable httpx wrapper with OTel trace extraction from `params._meta` and injection into outgoing headers
- **Acceptance:** Module importable; `api_get`, `api_post`, `api_patch` accept `context_carrier` param
- [x] Create `shared/mcp_client/` directory
- [x] Implement `api_get(base_url, path, context_carrier)` with `propagate.extract()` + `otel_context.attach/detach`
- [x] Implement `api_post(base_url, path, payload, context_carrier)`
- [x] Implement `api_patch(base_url, path, payload, context_carrier)`
- [x] Add 30s timeout (NFR-003)
- [x] Create `shared/mcp_client/requirements.txt` (httpx, opentelemetry-api, opentelemetry-sdk)

---

## User Story 1: Local MCP Server (US-003-01)

### Checkpoint: Local server spawnable via Stdio, returns 5 tools

#### T001: Create Local Server Structure
- **File(s):** `mcp_servers/local/`
- **Description:** Set up FastMCP 2.x project for Stdio transport
- **Acceptance:** Server imports without errors; `python -m mcp_servers.local.server` runs
- [x] Create directory structure (`mcp_servers/local/`)
- [x] Create `requirements.txt` (fastmcp≥2.0, pydantic-settings≥2.0, httpx≥0.27, opentelemetry-*)
- [x] Create `settings.py` with `api_url` pointing to `company-backend` (default `http://localhost:8000`)
- [x] Create `server.py` with FastMCP 2.x, `MCP_TRANSPORT=stdio` dispatch
- [x] Create `__init__.py`

#### T002: Create Local HTTP Client
- **File(s):** `mcp_servers/local/client.py`
- **Description:** Import shared client or create local wrapper calling `company-backend` API
- **Acceptance:** Client can call `company-backend` endpoints with traceparent injection
- **Depends on:** T000, `apps/company-backend/` (Phase 2 prerequisite)
- [x] Import `api_get` from `shared.mcp_client` (or copy pattern)
- [x] Verify trace context extracted from `context_carrier` and injected as `traceparent` header

#### T003: Implement Local Tools (5 tools)
- **File(s):** `mcp_servers/local/tools.py`
- **Description:** Implement 4 read-only tools + 1 ping tool with OTel spans and ToolError handling
- **Acceptance:** All tools return valid JSON; errors raise structured `ToolError`
- **Depends on:** T001, T002
- [x] `local__get_employee(employee_id: str, ctx: Context)` → GET `/api/employees/{id}`
- [x] `local__get_cost_center(cost_center_id: str, ctx: Context)` → GET `/api/cost-centers/{id}`
- [x] `local__get_org_chart(ctx: Context)` → GET `/api/org-chart`
- [x] `local__list_internal_projects(ctx: Context)` → GET `/api/projects`
- [x] `local__ping(ctx: Context)` → `{"status": "ok", "system": "local"}`
- [x] Wrap each tool in OTel span (`tracer.start_as_current_span`)
- [x] Raise `ToolError(error=..., code=..., tool=..., details={})` on failure

#### T004: Create Local Server Tests
- **File(s):** `mcp_servers/local/tests/`
- **Description:** Contract tests (mock httpx) and unit tests for client
- **Acceptance:** `pytest mcp_servers/local/tests/` passes; ≥80% coverage on tools.py + client.py
- **Depends on:** T003
- [x] Create `tests/` directory with `__init__.py`
- [x] Create `tests/test_tools.py` — mock httpx, test each tool success + error paths
- [x] Create `tests/test_client.py` — verify `context_carrier` → `traceparent` header
- [x] Create `tests/conftest.py` with `MockContext` fixture

---

## User Story 2: Salesforce MCP Server (US-003-02)

### Checkpoint: Salesforce server responds to list_tools on port 8010

#### T005: Create Salesforce Server Structure `[P]`
- **File(s):** `mcp_servers/salesforce/`
- **Description:** Set up FastMCP 2.x project for SSE transport on port 8010
- **Acceptance:** Server starts on port 8010; `list_tools` returns 7 tools
- [x] Create directory structure
- [x] Create `requirements.txt`
- [x] Create `settings.py` with `api_url=http://localhost:8001`
- [x] Create `server.py` with SSE transport, port 8010
- [x] Create `__init__.py`

#### T006: Create Salesforce HTTP Client
- **File(s):** `mcp_servers/salesforce/client.py`
- **Description:** Import shared client or create local wrapper calling `salesforce-backend` API
- **Acceptance:** Client propagates `traceparent` header from `context_carrier`
- **Depends on:** T000
- [x] Import `api_get`, `api_post`, `api_patch` from `shared.mcp_client`

#### T007: Implement Salesforce Tools (7 tools)
- **File(s):** `mcp_servers/salesforce/tools.py`
- **Description:** Implement 6 CRUD tools + 1 ping tool
- **Acceptance:** All tools call correct FastAPI endpoints; errors raise structured `ToolError`
- **Depends on:** T005, T006
- [x] `salesforce__list_accounts(ctx: Context)` → GET `/api/accounts`
- [x] `salesforce__get_account(account_id: str, ctx: Context)` → GET `/api/accounts/{id}`
- [x] `salesforce__create_account(name: str, industry: str, ctx: Context)` → POST `/api/accounts`
- [x] `salesforce__update_opportunity(opp_id: str, stage: str, ctx: Context)` → PATCH `/api/opportunities/{id}`
- [x] `salesforce__list_opportunities(ctx: Context)` → GET `/api/opportunities`
- [x] `salesforce__log_activity(account_id: str, activity_type: str, notes: str, ctx: Context)` → POST `/api/activities`
- [x] `salesforce__ping(ctx: Context)` → `{"status": "ok", "system": "salesforce"}`

#### T008: Create Salesforce Server Tests
- **File(s):** `mcp_servers/salesforce/tests/`
- **Description:** Contract tests (mock httpx) for all 7 tools
- **Acceptance:** `pytest mcp_servers/salesforce/tests/` passes; ≥80% coverage
- **Depends on:** T007
- [x] Create `tests/test_tools.py`
- [x] Create `tests/test_client.py`
- [x] Create `tests/conftest.py`

#### T009: Create Salesforce Dockerfile
- **File(s):** `mcp_servers/salesforce/Dockerfile`
- **Description:** Create container image for Azure Container Apps deployment
- **Acceptance:** `docker build` succeeds; container runs on port 8010
- **Depends on:** T007
- [x] Create `Dockerfile` (Python 3.12 slim, install deps, `CMD ["python", "-m", "mcp_servers.salesforce.server"]`)
- [x] Test image locally with `docker run -p 8010:8010`

---

## User Story 3: SAP MCP Server (US-003-03)

### Checkpoint: SAP server responds to list_tools on port 8011

#### T010: Create SAP Server Structure `[P]`
- **File(s):** `mcp_servers/sap/`
- **Description:** Set up FastMCP 2.x project for SSE transport on port 8011
- **Acceptance:** Server starts on port 8011; `list_tools` returns 7 tools
- [x] Create directory structure
- [x] Create `requirements.txt`
- [x] Create `settings.py` with `api_url=http://localhost:8002`
- [x] Create `server.py` with SSE transport, port 8011
- [x] Create `__init__.py`

#### T011: Create SAP HTTP Client
- **File(s):** `mcp_servers/sap/client.py`
- **Description:** Import shared client calling `sap-backend` API
- **Acceptance:** Client propagates `traceparent` header
- **Depends on:** T000
- [x] Import from `shared.mcp_client`

#### T012: Implement SAP Tools (7 tools)
- **File(s):** `mcp_servers/sap/tools.py`
- **Description:** Implement 6 CRUD tools + 1 ping tool
- **Acceptance:** All tools call correct FastAPI endpoints
- **Depends on:** T010, T011
- [x] `sap__get_inventory(item_id: str, ctx: Context)` → GET `/api/inventory/{id}`
- [x] `sap__list_materials(ctx: Context)` → GET `/api/materials`
- [x] `sap__create_purchase_order(vendor_id: str, items: list, ctx: Context)` → POST `/api/purchase-orders`
- [x] `sap__update_inventory(item_id: str, quantity: int, ctx: Context)` → PATCH `/api/inventory/{id}`
- [x] `sap__list_vendors(ctx: Context)` → GET `/api/vendors`
- [x] `sap__get_cost_center_spend(cost_center_id: str, ctx: Context)` → GET `/api/cost-centers/{id}/spend`
- [x] `sap__ping(ctx: Context)` → `{"status": "ok", "system": "sap"}`

#### T013: Create SAP Server Tests
- **File(s):** `mcp_servers/sap/tests/`
- **Description:** Contract tests for all 7 tools
- **Acceptance:** `pytest mcp_servers/sap/tests/` passes; ≥80% coverage
- **Depends on:** T012
- [x] Create `tests/test_tools.py`
- [x] Create `tests/test_client.py`
- [x] Create `tests/conftest.py`

#### T014: Create SAP Dockerfile
- **File(s):** `mcp_servers/sap/Dockerfile`
- **Description:** Container image for deployment
- **Acceptance:** Image builds and runs on port 8011
- **Depends on:** T012
- [x] Create `Dockerfile`
- [x] Test image locally

---

## User Story 4: Workday MCP Server (US-003-04)

### Checkpoint: Workday server responds to list_tools on port 8012

#### T015: Create Workday Server Structure `[P]`
- **File(s):** `mcp_servers/workday/`
- **Description:** Set up FastMCP 2.x project for SSE transport on port 8012
- **Acceptance:** Server starts on port 8012; `list_tools` returns 6 tools
- [x] Create directory structure
- [x] Create `requirements.txt`
- [x] Create `settings.py` with `api_url=http://localhost:8003`
- [x] Create `server.py` with SSE transport, port 8012
- [x] Create `__init__.py`

#### T016: Create Workday HTTP Client
- **File(s):** `mcp_servers/workday/client.py`
- **Description:** Import shared client calling `workday-backend` API
- **Acceptance:** Client propagates `traceparent` header
- **Depends on:** T000
- [x] Import from `shared.mcp_client`

#### T017: Implement Workday Tools (6 tools)
- **File(s):** `mcp_servers/workday/tools.py`
- **Description:** Implement 5 CRUD tools + 1 ping tool
- **Acceptance:** All tools call correct FastAPI endpoints
- **Depends on:** T015, T016
- [x] `workday__get_employee(employee_id: str, ctx: Context)` → GET `/api/employees/{id}`
- [x] `workday__list_employees(ctx: Context)` → GET `/api/employees`
- [x] `workday__create_leave_request(employee_id: str, start_date: str, end_date: str, ctx: Context)` → POST `/api/leave-requests`
- [x] `workday__update_employee(employee_id: str, department: str, ctx: Context)` → PATCH `/api/employees/{id}`
- [x] `workday__get_payroll_summary(employee_id: str, ctx: Context)` → GET `/api/payroll/{employee_id}`
- [x] `workday__ping(ctx: Context)` → `{"status": "ok", "system": "workday"}`

#### T018: Create Workday Server Tests
- **File(s):** `mcp_servers/workday/tests/`
- **Description:** Contract tests for all 6 tools
- **Acceptance:** `pytest mcp_servers/workday/tests/` passes; ≥80% coverage
- **Depends on:** T017
- [x] Create `tests/test_tools.py`
- [x] Create `tests/test_client.py`
- [x] Create `tests/conftest.py`

#### T019: Create Workday Dockerfile
- **File(s):** `mcp_servers/workday/Dockerfile`
- **Description:** Container image for deployment
- **Acceptance:** Image builds and runs on port 8012
- **Depends on:** T017
- [x] Create `Dockerfile`
- [x] Test image locally

---

## User Story 5: Jira MCP Server (US-003-05)

### Checkpoint: Jira server responds to list_tools on port 8013

#### T020: Create Jira Server Structure `[P]`
- **File(s):** `mcp_servers/jira/`
- **Description:** Set up FastMCP 2.x project for SSE transport on port 8013
- **Acceptance:** Server starts on port 8013; `list_tools` returns 7 tools
- [x] Create directory structure
- [x] Create `requirements.txt`
- [x] Create `settings.py` with `api_url=http://localhost:8004`
- [x] Create `server.py` with SSE transport, port 8013
- [x] Create `__init__.py`

#### T021: Create Jira HTTP Client
- **File(s):** `mcp_servers/jira/client.py`
- **Description:** Import shared client calling `jira-backend` API
- **Acceptance:** Client propagates `traceparent` header
- **Depends on:** T000
- [x] Import from `shared.mcp_client`

#### T022: Implement Jira Tools (7 tools)
- **File(s):** `mcp_servers/jira/tools.py`
- **Description:** Implement 6 CRUD tools + 1 ping tool
- **Acceptance:** All tools call correct FastAPI endpoints
- **Depends on:** T020, T021
- [x] `jira__list_issues(project_key: str, ctx: Context)` → GET `/api/issues?project={key}`
- [x] `jira__get_issue(issue_key: str, ctx: Context)` → GET `/api/issues/{key}`
- [x] `jira__create_issue(project_key: str, summary: str, issue_type: str, ctx: Context)` → POST `/api/issues`
- [x] `jira__update_issue_status(issue_key: str, status: str, ctx: Context)` → PATCH `/api/issues/{key}`
- [x] `jira__list_sprints(board_id: str, ctx: Context)` → GET `/api/boards/{id}/sprints`
- [x] `jira__add_comment(issue_key: str, body: str, ctx: Context)` → POST `/api/issues/{key}/comments`
- [x] `jira__ping(ctx: Context)` → `{"status": "ok", "system": "jira"}`

#### T023: Create Jira Server Tests
- **File(s):** `mcp_servers/jira/tests/`
- **Description:** Contract tests for all 7 tools
- **Acceptance:** `pytest mcp_servers/jira/tests/` passes; ≥80% coverage
- **Depends on:** T022
- [x] Create `tests/test_tools.py`
- [x] Create `tests/test_client.py`
- [x] Create `tests/conftest.py`

#### T024: Create Jira Dockerfile
- **File(s):** `mcp_servers/jira/Dockerfile`
- **Description:** Container image for deployment
- **Acceptance:** Image builds and runs on port 8013
- **Depends on:** T022
- [x] Create `Dockerfile`
- [x] Test image locally

---

## Final Integration & Validation (Wave 4)

#### T-FINAL-01: Tool Discovery Test
- **Description:** Verify `list_tools` returns correct count per server
- **Acceptance:** Local=5, SF=7, SAP=7, WD=6, Jira=7 (total 32)
- **Depends on:** T003, T007, T012, T017, T022
- [x] Test Local server tool count (5)
- [x] Test Salesforce server tool count (7)
- [x] Test SAP server tool count (7)
- [x] Test Workday server tool count (6)
- [x] Test Jira server tool count (7)

#### T-FINAL-02: End-to-End Tool Call Test
- **Description:** Call each tool against running FastAPI backends
- **Acceptance:** All tools return expected data from seeded database
- **Depends on:** T-FINAL-01, Phase 2 backends running
- [x] Test `local__get_employee` → company-backend
- [x] Test `salesforce__list_accounts` → salesforce-backend
- [x] Test `sap__get_inventory` → sap-backend
- [x] Test `workday__list_employees` → workday-backend
- [x] Test `jira__list_issues` → jira-backend

#### T-FINAL-03: Trace Propagation Test
- **Description:** Verify `traceparent` flows from MCP tool call to FastAPI backend
- **Acceptance:** Trace visible in Azure Monitor / stdout when OTel collector configured
- **Depends on:** T-FINAL-02
- [x] Call tool with `_meta.traceparent` set
- [x] Verify FastAPI backend receives same `traceparent` header
- [x] Verify OTel span chain is complete (MCP server → FastAPI)

#### T-FINAL-04: Error Handling Test
- **Description:** Verify structured `ToolError` returned on backend failures
- **Acceptance:** 404, 500, and timeout errors return `{error, code, tool, details}` schema
- **Depends on:** T-FINAL-01
- [x] Test 404 response → `ToolError(code="404")`
- [x] Test 500 response → `ToolError(code="500")`
- [x] Test timeout → `ToolError(code="TIMEOUT")`

---

## Task Summary

| Status | Count |
|--------|-------|
| Total Tasks | 29 |
| Completed | 29 |
| In Progress | 0 |
| Not Started | 0 |

---

## Execution Wave DAG

```mermaid
flowchart TB
    subgraph Wave0 [Wave 0 - Shared Infrastructure]
        T000[Shared HTTP Client]
    end

    subgraph Wave1 [Wave 1 - Server Setup - Parallel]
        T001[Local Setup]
        T005[SF Setup]
        T010[SAP Setup]
        T015[WD Setup]
        T020[Jira Setup]
    end

    subgraph Wave2 [Wave 2 - Clients]
        T002[Local Client]
        T006[SF Client]
        T011[SAP Client]
        T016[WD Client]
        T021[Jira Client]
    end

    subgraph Wave3 [Wave 3 - Tools & Tests]
        T003[Local Tools 5]
        T004[Local Tests]
        T007[SF Tools 7]
        T008[SF Tests]
        T012[SAP Tools 7]
        T013[SAP Tests]
        T017[WD Tools 6]
        T018[WD Tests]
        T022[Jira Tools 7]
        T023[Jira Tests]
    end

    subgraph Wave3b [Wave 3b - Dockerfiles]
        T009[SF Docker]
        T014[SAP Docker]
        T019[WD Docker]
        T024[Jira Docker]
    end

    subgraph Wave4 [Wave 4 - Validation]
        TF1[Tool Discovery]
        TF2[E2E Test]
        TF3[Trace Test]
        TF4[Error Test]
    end

    T000 --> T002
    T000 --> T006
    T000 --> T011
    T000 --> T016
    T000 --> T021

    T001 --> T002 --> T003 --> T004
    T005 --> T006 --> T007 --> T008 --> T009
    T010 --> T011 --> T012 --> T013 --> T014
    T015 --> T016 --> T017 --> T018 --> T019
    T020 --> T021 --> T022 --> T023 --> T024

    T004 --> TF1
    T008 --> TF1
    T013 --> TF1
    T018 --> TF1
    T023 --> TF1

    TF1 --> TF2 --> TF3
    TF1 --> TF4
```

---

## Notes

- **Prerequisite:** `apps/company-backend/` must exist before T002 (Local HTTP Client) can be tested
- All 5 MCP servers can be developed in parallel after T000 (shared client)
- Local server is simpler (Stdio transport, no Dockerfile)
- SSE servers share identical patterns — T005/T010/T015/T020 are essentially copies with different ports
- **Tool counts updated per clarification CL-004:** 5+7+7+6+7 = 32 tools (incl. ping)
- **No retry policy (CL-007):** MCP servers fail-fast; Hub decides on retry
- **FastMCP 2.x (CL-003):** All servers use `fastmcp≥2.0` with `Context` parameter and `ToolError`

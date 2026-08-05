# System Architecture — Agentic AI Hub

**Project:** Multi-Agent Report Generation & Data Synchronisation Hub  
**Last Updated:** 2026-07-05

---

## 1. Full System Diagram

```
╔══════════════════════════════════════════════════════════════════════════════╗
║                         DEVELOPER / BROWSER                                  ║
║                                                                              ║
║   ┌──────────────────────────────────────────────────────────────────────┐   ║
║   │              Hub Frontend  (React 18 + TypeScript + Vite)            │   ║
║   │                     http://localhost:3000                            │   ║
║   │                                                                      │   ║
║   │  ┌─────────────┐  ┌─────────────┐  ┌──────────────┐  ┌───────────┐  │   ║
║   │  │  ChatPanel  │  │ NodeTracker │  │  Obs. Feed   │  │  Report   │  │   ║
║   │  │  (SSE chat) │  │(live nodes) │  │ (50 FIFO)    │  │  Archive  │  │   ║
║   │  └──────┬──────┘  └──────┬──────┘  └──────┬───────┘  └─────┬─────┘  │   ║
║   └─────────┼───────────────┼────────────────┼─────────────────┼────────┘   ║
║             │ POST /api/chat │ GET /api/graph/events (SSE)      │            ║
╚═════════════╪═══════════════╪════════════════╪═════════════════╪════════════╝
              │               │                │                 │
╔═════════════╪═══════════════╪════════════════╪═════════════════╪═══════════╗
║             ▼               ▼                ▼                 ▼           ║
║   ┌──────────────────────────────────────────────────────────────────────┐  ║
║   │                 Hub Backend  (FastAPI + LangGraph)                   │  ║
║   │                     http://localhost:5000                            │  ║
║   │                                                                      │  ║
║   │  REST:  POST /api/chat          GET /api/health                      │  ║
║   │         POST /api/health/refresh GET /api/reports                    │  ║
║   │         GET  /api/reports/{id}/download                              │  ║
║   │         GET  /api/graph/events   GET /api/traces/{id}                │  ║
║   │         DELETE /api/maintenance/cleanup                              │  ║
║   │                                                                      │  ║
║   │  ┌─────────────────────────────────────────────────────────────┐    │  ║
║   │  │              LangGraph StateGraph  (Tri-Agent)               │    │  ║
║   │  │                                                              │    │  ║
║   │  │  ┌──────────┐    ┌─────────────────┐   ┌──────────────────┐  │    │  ║
║   │  │  │  INGEST  │───▶│  DATA GATHERING │──▶│    ANALYSIS      │  │    │  ║
║   │  │  │ classify │    │  Agent (60s TO) │   │  Agent (60s TO)  │  │    │  ║
║   │  │  │  intent  │    │                 │   │                  │  │    │  ║
║   │  │  └──────────┘    │ • LLM selects   │   │ • Short-circuit  │  │    │  ║
║   │  │       │          │   tools         │   │   if ops ok      │  │    │  ║
║   │  │  clarification   │ • Calls MCPPool │   │ • LLM validates  │  │    │  ║
║   │  │  needed?         │ • 32 tools avail│   │ • Read-back (W)  │  │    │  ║
║   │  │       │          └─────────────────┘   │ • Retry ≤3× on   │  │    │  ║
║   │  │  ┌────▼──────┐                         │   real failures  │  │    │  ║
║   │  │  │CLARIFY    │   retry (max 3)◄─────── └───────┬──────────┘  │    │  ║
║   │  │  └───────────┘                                 │             │    │  ║
║   │  │                           all ops ok OR valid? │             │    │  ║
║   │  │                                                ▼             │    │  ║
║   │  │  ┌──────────────┐    ┌──────────────────────────────────┐   │    │  ║
║   │  │  │ ERROR SUMMARY│◄───│        REPORT COMPILER           │   │    │  ║
║   │  │  │ (retries     │    │  Agent (60s TO)                  │   │    │  ║
║   │  │  │  exhausted + │    │  • GPT-4o narrative              │   │    │  ║
║   │  │  │  no data)    │    │  • MarkdownBuilder + Jinja2      │   │    │  ║
║   │  │  └──────────────┘    │  • xhtml2pdf → A4 PDF            │   │    │  ║
║   │  │                      │  • Archive hub.report_archive    │   │    │  ║
║   │  │                      └──────────────────────────────────┘   │    │  ║
║   │  └─────────────────────────────────────────────────────────────┘    │  ║
║   │                                                                      │  ║
║   │  ┌─────────────────────────────────────────────────────────────┐    │  ║
║   │  │                  MCP Client Pool                             │    │  ║
║   │  │  • Exponential backoff 1s→60s on connect failure            │    │  ║
║   │  │  • Degraded mode: operates with partial server set          │    │  ║
║   │  │  • POST /api/health/refresh triggers live re-probe          │    │  ║
║   │  │                                                              │    │  ║
║   │  │  ┌────────────┐  ┌────────────┐  ┌────────────┐            │    │  ║
║   │  │  │Local Client│  │  SF Client │  │  SAP Client│            │    │  ║
║   │  │  │  (Stdio)   │  │ (SSE/HTTP) │  │ (SSE/HTTP) │            │    │  ║
║   │  │  └─────┬──────┘  └──────┬─────┘  └──────┬─────┘            │    │  ║
║   │  │        │                │               │                   │    │  ║
║   │  │  ┌─────────────┐  ┌─────────────┐       │                   │    │  ║
║   │  │  │Workday Clt  │  │ Jira Client │       │                   │    │  ║
║   │  │  │ (SSE/HTTP)  │  │ (SSE/HTTP)  │       │                   │    │  ║
║   │  │  └──────┬──────┘  └──────┬──────┘       │                   │    │  ║
║   │  └─────────┼────────────────┼───────────────┼───────────────────┘    │  ║
║   └────────────┼────────────────┼───────────────┼────────────────────────┘  ║
╚════════════════╪════════════════╪═══════════════╪════════════════════════════╝
                 │                │               │
       ┌─────────┘      ┌─────────┘     ┌─────────┘
       ▼                ▼               ▼
╔═══════════╗  ╔════════════════╗  ╔══════════════╗  ╔═════════════╗
║  LOCAL    ║  ║ SALESFORCE MCP ║  ║   SAP MCP    ║  ║ WORKDAY MCP ║
║ MCP SVR   ║  ║  SSE :4000/mcp ║  ║ SSE :4001/mcp║  ║SSE :4002/mcp║
║ (Stdio)   ║  ║  7 tools       ║  ║  7 tools     ║  ║  6 tools    ║
║ 5 tools   ║  ╚═══════╤════════╝  ╚═══════╤══════╝  ╚══════╤══════╝
╚═════╤═════╝          │                   │                │
      │                ▼                   ▼                ▼
      │         ╔════════════╗    ╔══════════════╗  ╔═══════════════╗
      │         ║ salesforce ║    ║     sap      ║  ║    workday    ║
      │         ║  -backend  ║    ║   -backend   ║  ║   -backend    ║
      │         ║   :5001    ║    ║    :5002     ║  ║    :5003      ║
      │         ╚════════════╝    ╚══════════════╝  ╚═══════════════╝
      │
      ▼                              ╔════════════╗
 ╔═══════════╗                       ║  JIRA MCP  ║
 ║  (Stdio)  ║                       ║SSE :4003   ║
 ║ subprocess║                       ║  7 tools   ║
 ║ (no port) ║                       ╚═════╤══════╝
 ╚═══════════╝                             │
                                    ╔══════╧══════╗
                                    ║ jira-backend║
                                    ║    :5004    ║
                                    ╚═════════════╝

              ╔══════════════════════════════════════╗
              ║       PostgreSQL  (port 5432)         ║
              ║       Database: mcp_demo              ║
              ║                                       ║
              ║  Schema: salesforce  (accounts,       ║
              ║           contacts, opportunities,    ║
              ║           activities)                 ║
              ║  Schema: sap         (inventory,      ║
              ║           materials, vendors,         ║
              ║           purchase_orders)            ║
              ║  Schema: workday     (employees,      ║
              ║           leave_requests, payroll,    ║
              ║           positions)                  ║
              ║  Schema: jira        (issues,         ║
              ║           sprints, comments, boards)  ║
              ║  Schema: hub         (report_archive) ║
              ╚══════════════════════════════════════╝
```

---

## 2. Port Map

| Service | Port | Protocol | Description |
|---------|------|----------|-------------|
| PostgreSQL | **5432** | TCP | Non-default port — all backends connect here |
| company-backend | **8000** | HTTP | Internal company data (employees, org chart, projects) |
| salesforce-backend | **5001** | HTTP | Salesforce CRM simulation |
| sap-backend | **5002** | HTTP | SAP ERP simulation |
| workday-backend | **8003** | HTTP | Workday HRM simulation |
| jira-backend | **8004** | HTTP | Jira PM simulation |
| hub-backend | **5000** | HTTP + SSE | Agentic hub (LangGraph + FastAPI) |
| salesforce-mcp | **4000** | SSE/HTTP | FastMCP 3.4.2 server for Salesforce |
| sap-mcp | **4001** | SSE/HTTP | FastMCP 3.4.2 server for SAP |
| workday-mcp | **4002** | SSE/HTTP | FastMCP 3.4.2 server for Workday |
| jira-mcp | **4003** | SSE/HTTP | FastMCP 3.4.2 server for Jira |
| local-mcp | **Stdio** | stdin/stdout | Spawned as subprocess by Hub; do NOT start manually |
| hub-frontend | **3000** | HTTP | React dashboard (Vite dev server) |

---

## 3. MCP Tool Registry (32 total)

### Local MCP — 5 tools (Stdio, spawned by hub)
| Tool | Operation | Description |
|------|-----------|-------------|
| `local__get_employee` | read | Get employee record by ID |
| `local__get_cost_center` | read | Get cost center by ID |
| `local__get_org_chart` | read | Full company org chart |
| `local__list_internal_projects` | read | List all internal projects |
| `local__ping` | ping | Health check |

### Salesforce MCP — 7 tools (SSE :4000)
| Tool | Operation | Description |
|------|-----------|-------------|
| `salesforce__list_accounts` | read | List all CRM accounts (unwraps paginated `items`) |
| `salesforce__get_account` | read | Get account by ID |
| `salesforce__create_account` | write | Create new account |
| `salesforce__update_opportunity` | write | Update opportunity stage |
| `salesforce__list_opportunities` | read | List all opportunities (unwraps paginated `items`) |
| `salesforce__log_activity` | write | Log CRM activity |
| `salesforce__ping` | ping | Health check |

### SAP MCP — 7 tools (SSE :4001)
| Tool | Operation | Description |
|------|-----------|-------------|
| `sap__get_inventory` | read | Get inventory item by ID |
| `sap__list_materials` | read | List all materials (unwraps paginated `items`) |
| `sap__create_purchase_order` | write | Create purchase order |
| `sap__update_inventory` | write | Update inventory quantity |
| `sap__list_vendors` | read | List all vendors (unwraps paginated `items`) |
| `sap__get_cost_center_spend` | read | Get cost center spend |
| `sap__ping` | ping | Health check |

### Workday MCP — 6 tools (SSE :4002)
| Tool | Operation | Description |
|------|-----------|-------------|
| `workday__get_employee` | read | Get employee by ID |
| `workday__list_employees` | read | List all employees (unwraps paginated `items`) |
| `workday__create_leave_request` | write | Create leave request |
| `workday__update_employee` | write | Update employee department |
| `workday__get_payroll_summary` | read | Get payroll summary |
| `workday__ping` | ping | Health check |

### Jira MCP — 7 tools (SSE :4003)
| Tool | Operation | Description |
|------|-----------|-------------|
| `jira__list_issues` | read | List issues for a project (unwraps paginated `items`) |
| `jira__get_issue` | read | Get issue by key |
| `jira__create_issue` | write | Create new issue |
| `jira__update_issue_status` | write | Update issue status |
| `jira__list_sprints` | read | List sprints for a board (unwraps paginated `items`) |
| `jira__add_comment` | write | Add comment to issue |
| `jira__ping` | ping | Health check |

---

## 4. Tri-Agent Workflow (Detailed)

```
User Message
     │
     ▼
┌─────────────────────────────────────────────────────┐
│  INGEST NODE                                         │
│  • SSE: node_start: ingest                           │
│  • classify_intent(message, llm) → GPT-4o            │
│  • Intents: read_report | write_update | mixed |     │
│             clarification_needed | unknown           │
└───────────────┬──────────────────────────────────────┘
                │
                ├──[clarification_needed]──▶ CLARIFICATION NODE
                │                            • Polite reply with examples
                │                            • SSE: agent_message
                │
                ▼
┌─────────────────────────────────────────────────────┐
│  DATA GATHERING AGENT  (asyncio.wait_for 60s)        │
│                                                      │
│  1. Re-classify intent (uses messages[-1])           │
│  2. llm.bind_tools(all_32_tools)                     │
│  3. LLM chooses tools based on message + intent      │
│  4. For each tool_call:                              │
│     • Resolve from tool_map by name                  │
│     • await tool.ainvoke(tool_args)                  │
│     • Append to tool_outputs + operation_statuses    │
│  5. Returns: tool_outputs, operation_statuses        │
│                                                      │
│  SSE events: node_end + tool_result / tool_error     │
└───────────────────────────────────────────────────┬──┘
                                                    │
                                                    ▼
┌─────────────────────────────────────────────────────┐
│  ANALYSIS AGENT  (asyncio.wait_for 60s)              │
│                                                      │
│  SHORT-CIRCUIT (router): if all ops succeeded →      │
│    skip LLM validation, go to REPORT COMPILER        │
│                                                      │
│  Otherwise:                                          │
│  1. Read-back for write ops (see _READBACK_MAP)      │
│  2. LLM validates tool_outputs quality               │
│     Prompt: only retry on real failures, never       │
│     for "incomplete" data                            │
│  3. If needs_retry AND retry_count < 3:              │
│     → return retry_count+1, go back to DATA GATHER   │
│                                                      │
│  SSE events: node_end (analysis)                     │
└───────────────────────────────────────────────────┬──┘
                                                    │
          ┌─────────────────────────────────────────┘
          │
          ├──[retry_count >= 3 AND no successes]──▶ ERROR SUMMARY
          │                                           • Partial data msg
          │                                           • SSE: agent_message
          ▼
┌─────────────────────────────────────────────────────┐
│  REPORT COMPILER AGENT  (asyncio.wait_for 60s)       │
│                                                      │
│  1. GPT-4o writes executive narrative (Markdown)     │
│  2. MarkdownBuilder.build():                         │
│     • Jinja2 template (read/write/mixed variants)    │
│     • _format_result() unwraps MCP content-blocks    │
│       [{"type":"text","text":"...JSON..."}] → table  │
│     • _list_to_table() → Markdown table              │
│  3. pdf_generator.generate():                        │
│     • Markdown → HTML (python-markdown library)      │
│     • Jinja2 base_report.html template (autoescape=F)│
│     • xhtml2pdf.pisa → A4 PDF bytes                  │
│  4. ReportArchiver.archive() → hub.report_archive    │
│     (30-day TTL, JSONB metadata)                     │
│                                                      │
│  SSE events: node_end, report_ready, agent_message   │
└─────────────────────────────────────────────────────┘
```

### Read-back Verification Map (`_READBACK_MAP`)

Write tools that trigger a read-back after execution:

| Write Tool | Read-back Tool | Notes |
|---|---|---|
| `salesforce__create_account` | `salesforce__list_accounts` | No params needed |
| `salesforce__update_opportunity` | `salesforce__list_opportunities` | No params needed |
| `sap__create_purchase_order` | `sap__list_vendors` | No params needed |
| `sap__update_inventory` | `sap__list_materials` | No params needed |
| `workday__update_employee` | `workday__list_employees` | No params needed |
| `workday__create_leave_request` | `workday__list_employees` | No params needed |
| Jira write tools | — | Intentionally excluded — all Jira read tools require `project_key` / `issue_key` |

---

## 5. Data Flow with OTel Trace Propagation

```
Browser ──POST /api/chat──▶ Hub Backend
                               │
                    [OTel span: hub.chat.request]
                               │
                    [OTel span: hub.graph.execute]
                               │
              ┌────────────────┼──────────────────────┐
              │                │                      │
 [hub.agent.data_gathering] [hub.agent.analysis] [hub.agent.report_compiler]
              │
   await tool.ainvoke(args)
              │
   MCP SSE call with RequestContext
   ctx.request_context.meta contains:
     traceparent: "00-<trace_id>-<span_id>-01"
              │
   MCP Server _carrier(ctx) extracts headers
   Propagates to backend API via httpx x-headers
```

> **FastMCP 3.4.2 note:** Context metadata is accessed via `ctx.request_context.meta.model_dump()`, not `ctx.meta` (which was removed in FastMCP ≥ 2.x).

---

## 6. Database Schema

```sql
-- Schema isolation: one schema per enterprise system
CREATE SCHEMA salesforce;
CREATE SCHEMA sap;
CREATE SCHEMA workday;
CREATE SCHEMA jira;
CREATE SCHEMA hub;

-- salesforce
CREATE TABLE salesforce.accounts (
    id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    industry VARCHAR(100),
    annual_revenue NUMERIC(15,2),
    website VARCHAR(255),
    phone VARCHAR(50),
    billing_city VARCHAR(100),
    billing_country VARCHAR(100),
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE TABLE salesforce.opportunities (
    id VARCHAR(20) PRIMARY KEY,
    account_id VARCHAR(20) REFERENCES salesforce.accounts(id),
    name VARCHAR(255),
    stage_id INTEGER,
    amount NUMERIC(15,2),
    close_date DATE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
-- Also: salesforce.contacts, salesforce.activities

-- sap
CREATE TABLE sap.inventory (
    id VARCHAR(20) PRIMARY KEY,
    material_id VARCHAR(50),
    quantity INTEGER,
    unit VARCHAR(20),
    location VARCHAR(100),
    created_at TIMESTAMPTZ DEFAULT NOW()
);
-- Also: sap.materials, sap.vendors, sap.purchase_orders, sap.cost_centers

-- workday
CREATE TABLE workday.employees (
    id VARCHAR(20) PRIMARY KEY,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    department VARCHAR(100),
    position_id VARCHAR(20),
    hire_date DATE,
    salary NUMERIC(12,2),
    created_at TIMESTAMPTZ DEFAULT NOW()
);
-- Also: workday.leave_requests, workday.payroll, workday.positions

-- jira
CREATE TABLE jira.issues (
    id VARCHAR(20) PRIMARY KEY,
    project_key VARCHAR(20),
    summary VARCHAR(500),
    issue_type VARCHAR(50),
    status VARCHAR(50),
    assignee_id VARCHAR(20),
    created_at TIMESTAMPTZ DEFAULT NOW()
);
-- Also: jira.boards, jira.sprints, jira.comments

-- hub
CREATE TABLE hub.report_archive (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    filename        VARCHAR(255) NOT NULL,
    intent          VARCHAR(50) NOT NULL,      -- read_report | write_update | mixed
    trace_id        VARCHAR(64) NOT NULL,
    pdf_path        VARCHAR(500) NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    metadata        JSONB DEFAULT '{}',        -- system_sources, tool_count, etc.
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    expires_at      TIMESTAMPTZ NOT NULL       -- NOW() + 30 days
);
```

---

## 7. Graph State Definition

```python
class GraphState(TypedDict):
    messages:                    Annotated[list, add_messages]  # accumulates
    intent:                      Literal["read_report", "write_update",
                                         "mixed", "clarification_needed", "unknown"]
    active_agent:                str
    tool_outputs:                list[dict]     # replaced each node run
    operation_statuses:          list[OperationStatus]  # replaced each node run
    validation_results:          dict
    cross_system_dependencies_met: bool
    markdown_report:             Optional[str]
    pdf_bytes:                   Optional[bytes]
    report_metadata:             Optional[dict]
    trace_id:                    str
    span_ids:                    list[str]
    node_execution_log:          list[NodeLogEntry]  # rolling last-6
    retry_count:                 int            # max 3 before error_summary

MAX_RETRY_COUNT = 3
```

---

## 8. Known Implementation Details

### Backend Response Format
All enterprise backend list endpoints return paginated JSON:
```json
{"items": [...], "total": 20, "page": 1, "size": 20, "pages": 1}
```
Each MCP list tool extracts `result.get("items", result)` before returning, satisfying FastMCP's `-> list` return-type validation.

### PDF Generator
Uses `xhtml2pdf` (pure Python). The Jinja2 environment for the HTML template has `autoescape=False` — the `{{ content }}` variable is already rendered HTML from the `markdown` library and must not be re-escaped.

### Routing Short-Circuit
```python
def route_after_analysis(state):
    # All tools succeeded → skip LLM validation retry loop entirely
    if operation_statuses and all(op["success"] for op in operation_statuses):
        return "report_compiler"
    # ... normal retry/error logic
```

### MCP Server Restart Requirement
MCP servers (ports 4000–4003) do **not** use `--reload`. Any change to `mcp_servers/*/tools.py` requires a manual kill-and-restart of the affected server process.

---

## 9. Key Architectural Principles (ADRs)

| Principle | Decision | Rationale |
|---|---|---|
| **Async-First** | All I/O uses `async/await`; no `psycopg2` | Uvicorn is async; blocking calls deadlock the event loop |
| **Protocol Boundary** | Hub NEVER calls enterprise APIs directly | MCP is the only gateway; enforces decoupling |
| **Schema Isolation** | Each system owns its PostgreSQL schema | Prevents cross-system data pollution |
| **1-to-1 MCP Mapping** | One MCP server per enterprise system | Clear ownership; independent scaling |
| **Graceful Degradation** | Hub operates with partial MCP set | Demo can continue if one server is down |
| **No WeasyPrint** | xhtml2pdf used instead | WeasyPrint requires GTK3 (unavailable on Windows without separate install) |
| **OTel Everywhere** | W3C traceparent through every layer | End-to-end distributed trace across browser → hub → MCP → backend |

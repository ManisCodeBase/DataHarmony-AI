# Agentic AI Hub - Specification

**Feature ID:** 004-agentic-hub  
**Status:** [DONE]  
**Created:** 2026-06-20  
**Updated:** 2026-07-06

---

## 1. Overview

### 1.1 Purpose
Build the central LangGraph-powered Hub that acts as the MCP Host, orchestrates a tri-agent workflow over 5 MCP servers, produces PDF reports, and exposes a real-time React dashboard.

### 1.2 Background
The Hub is the **nerve center** of the entire system. It maintains 5 persistent MCP Client connections, runs a stateful LangGraph tri-agent workflow on every user chat message, generates PDF reports from multi-system data, and streams real-time node execution state to the frontend.

### 1.3 Goals
- Create MCP Host with 5 client connections (1 Stdio + 4 SSE)
- Implement tri-agent LangGraph workflow (Data Gathering → Analysis → Report Compiler)
- Build PDF generation pipeline (Markdown → xhtml2pdf → bytes, pure Python, no native deps)
- Create React dashboard with chat, node tracker, and report archive
- Propagate OpenTelemetry traces across all hops

### 1.4 Non-Goals
- User authentication (open demo)
- Report scheduling / cron triggers
- Multi-tenant support

---

## 2. User Stories

### US-004-01: MCP Host Connection
**As a** Hub backend  
**I want** to maintain persistent connections to all 5 MCP servers  
**So that** I can discover and invoke tools dynamically

#### Acceptance Criteria
- [x] Hub spawns local MCP server as subprocess (Stdio)
- [x] Hub connects to 4 SSE MCP servers on startup
- [x] Hub starts with available servers if some are unavailable (degraded mode)
- [x] Unavailable tools marked as disabled in tool registry
- [x] Tool registry populated with 32 tools across all servers (27 CRUD + 5 ping)
- [x] Connection health reported via `/api/health` (includes per-server status)
- [x] Exponential backoff reconnection (1s, 2s, 4s... max 60s) on SSE connection loss

### US-004-02: Tri-Agent Workflow
**As a** user chatting with the Hub  
**I want** my requests processed by specialized agents  
**So that** I get accurate data gathering, validation, and reporting

#### Acceptance Criteria
- [x] Data Gathering Agent extracts intent and calls appropriate tools
- [x] Data Gathering Agent asks for clarification when intent is ambiguous
- [x] Analysis Agent validates tool outputs and verifies write operations
- [x] Report Compiler Agent generates Markdown from validated data
- [x] State flows correctly between agents via GraphState
- [x] Each agent has 60-second execution timeout (180s max total)
- [x] Retry logic for failed validations (max 3 retries)
- [x] Partial results returned with warnings when retries exhausted

### US-004-03: PDF Report Generation
**As a** user requesting a report  
**I want** a downloadable PDF of the gathered data  
**So that** I can share insights with stakeholders

#### Acceptance Criteria
- [x] Markdown report generated with Jinja2 templates
- [x] xhtml2pdf (pure Python, no native deps) converts Markdown → HTML → PDF (A4 Portrait format)
- [x] PDF named as `report_{timestamp}_{intent}.pdf`
- [x] PDF archived to `hub.report_archive` table
- [x] Reports auto-deleted after 30 days retention
- [x] Download URL returned in chat response
- [x] Report includes trace ID for debugging

### US-004-04: Real-Time Dashboard
**As a** demo presenter  
**I want** a visual dashboard showing agent activity  
**So that** observers can see the multi-agent orchestration in action

#### Acceptance Criteria
- [x] Chat panel for user interaction (in-memory session, clears on refresh)
- [x] Node tracker showing current state + last 5 completed states
- [x] Observability feed with last 50 tool execution logs (FIFO)
- [x] Tool errors displayed as red-highlighted entries
- [x] Inline warnings for MCP failures: "⚠️ {System} unavailable"
- [x] Report archive with download links
- [x] SSE stream for real-time updates

---

## 3. Functional Requirements

### 3.1 Backend Requirements

| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-001 | MCP Client pool managing 5 connections | Must | Pool.py |
| FR-002 | LangGraph StateGraph with 3 agent nodes | Must | graph_builder.py |
| FR-003 | Conditional routing based on intent | Must | router.py |
| FR-004 | PDF generation pipeline | Must | report/ module |
| FR-005 | SSE endpoint for graph events | Must | /api/graph/events |
| FR-006 | Report archival to PostgreSQL | Must | hub.report_archive |

### 3.2 Frontend Requirements

| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-007 | Chat panel with message history | Must | ChatPanel component |
| FR-008 | Node tracker visualization | Must | NodeTracker component |
| FR-009 | Tool execution log display | Should | ObservabilityFeed component |
| FR-010 | Report archive with downloads | Must | ReportArchive component |

---

## 4. Non-Functional Requirements

| ID | Category | Requirement |
|----|----------|-------------|
| NFR-001 | Performance | Chat response < 10 seconds for simple queries |
| NFR-002 | Performance | Agent execution timeout: 60s per agent, 180s max total |
| NFR-003 | Observability | Full distributed trace across all services |
| NFR-004 | Reliability | Graceful handling of MCP connection failures (degraded mode) |
| NFR-005 | Reliability | Exponential backoff reconnection for dropped connections |
| NFR-006 | UX | Real-time feedback during agent execution |
| NFR-007 | UX | Inline warnings for partial/failed operations |

---

## 5. Dependencies

### 5.1 Depends On
- 001-architecture (graph design, state schema)
- 002-simulated-products (data sources for tools)
- 003-mcp-servers (tool providers)

### 5.2 Depended By
- 005-azure-deployment (deploys Hub)

---

## 6. GraphState Schema

```python
class OperationStatus(TypedDict):
    system: str
    tool_name: str
    operation: str          # "create", "update", "delete", or "read"
    success: bool
    error_message: Optional[str]


class NodeLogEntry(TypedDict):
    node: str
    started_at: str         # ISO-8601 UTC
    ended_at: Optional[str]
    duration_ms: Optional[float]
    status: str             # "running" | "completed" | "failed"
    tool_calls: list[dict]


class GraphState(TypedDict):
    messages: Annotated[list, add_messages]
    intent: Literal["read_report", "write_update", "mixed", "clarification_needed", "unknown"]
    active_agent: str
    tool_outputs: list[dict]          # full tool call records
    operation_statuses: list[OperationStatus]
    validation_results: dict          # LLM analysis output
    cross_system_dependencies_met: bool
    markdown_report: Optional[str]
    pdf_bytes: Optional[bytes]
    report_metadata: Optional[dict]
    trace_id: str
    span_ids: list[str]
    node_execution_log: list[NodeLogEntry]   # capped at 6 entries
    retry_count: int                          # max 3 (MAX_RETRY_COUNT)
```
    operation_statuses: list[OperationStatus]
    validation_results: dict
    cross_system_dependencies_met: bool
    markdown_report: Optional[str]
    pdf_bytes: Optional[bytes]
    report_metadata: Optional[dict]
    trace_id: str
    span_ids: list[str]
    node_execution_log: list[dict]
    retry_count: int
```

---

## 7. Agent Responsibilities

| Agent | LLM | MCP Systems | Primary Output |
|-------|-----|-------------|----------------|
| Data Gathering | GPT-4o | All 5 MCP servers | `tool_outputs`, `operation_statuses` |
| Analysis | GPT-4o | Read-back calls | `validation_results`, `cross_system_dependencies_met` |
| Report Compiler | GPT-4o | None (state only) | `markdown_report`, `pdf_bytes` |

---

## 8. Out of Scope

- User authentication and authorization
- Multi-language report generation
- Report templates customization UI
- Scheduled/triggered reports

---

## 9. Clarifications

**Session Date:** 2026-06-22

### 9.1 MCP Connection Management

| Question | Decision |
|----------|----------|
| If MCP servers are unavailable at startup, what happens? | **Start with available servers**, mark unavailable tools as disabled. Hub operates in degraded mode. |
| Reconnection strategy for dropped SSE connections? | **Exponential backoff** (1s, 2s, 4s, 8s... max 60s) |

### 9.2 Agent Workflow Error Handling

| Question | Decision |
|----------|----------|
| When all 3 validation retries are exhausted? | **Return partial results** with clear warning about what failed |
| Timeout for individual agent execution? | **60 seconds per agent** (180s max total workflow) |
| When Data Gathering Agent cannot determine intent? | **Ask user for clarification** before proceeding |

### 9.3 PDF Report Configuration

| Question | Decision |
|----------|----------|
| Default PDF format? | **A4 Portrait** (standard business reports) |
| Report naming convention? | `report_{timestamp}_{intent}.pdf` (e.g., `report_20260622_143052_sales_summary.pdf`) |
| Report retention period? | **30 days** (automatic cleanup via scheduled job) |

### 9.4 Dashboard State & History

| Question | Decision |
|----------|----------|
| Node tracker history display? | **Current state + last 5 completed states** |
| Observability feed entry limit? | **Last 50 entries** (FIFO eviction) |
| Chat history persistence? | **In-memory per session only** (clears on browser refresh) |

### 9.5 Error Presentation

| Question | Decision |
|----------|----------|
| MCP server failure presentation? | **Inline warning** in chat response: "⚠️ {System} unavailable, partial data shown" |
| Tool execution error display? | **Red-highlighted entry** with error summary in observability feed |

### 9.6 OperationStatus Structure Definition

```python
class OperationStatus(TypedDict):
    system: str          # e.g., "salesforce", "sap", "workday"
    tool_name: str       # e.g., "salesforce_create_account"
    operation: str       # e.g., "create", "update", "read"
    success: bool        # True if operation succeeded
    error_message: Optional[str]  # None if success, error details if failed
```

---

## Review & Acceptance Checklist

- [x] All user stories have clear acceptance criteria
- [x] Requirements are testable and measurable
- [x] Dependencies are identified and documented
- [x] Non-functional requirements are specified
- [x] GraphState schema defined
- [x] Clarifications documented (2026-06-22)

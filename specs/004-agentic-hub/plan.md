# Agentic AI Hub - Technical Plan

**Feature ID:** 004-agentic-hub  
**Spec Reference:** [spec.md](./spec.md)  
**Status:** [DONE]  
**Created:** 2026-06-20  
**Updated:** 2026-07-06

---

## 1. Constitution Compliance Check

Before implementation, verify alignment with project principles:

- [x] Architecture principles followed (Hub as MCP Host, 1-to-1 mapping respected)
- [x] Code quality standards will be met (type hints, async-first, stateful graph)
- [x] Testing requirements understood (integration tests for graph, contract tests for MCP)
- [x] Observability standards included (full trace propagation through agents)
- [x] Security constraints addressed (no hardcoded secrets, Key Vault in prod, Pydantic validation)
- [x] Performance requirements met (60s agent timeout, <10s simple queries)

---

## 2. Technical Overview

### 2.1 Solution Summary

Build the Hub as a FastAPI backend with LangGraph for tri-agent orchestration, an MCP client pool managing 5 persistent connections (1 Stdio + 4 SSE), and a React dashboard for real-time visualization. The Hub acts as the MCP Host, maintaining tool registry with 32 tools, and provides PDF report generation with xhtml2pdf (pure Python, no native deps).

### 2.2 Architecture Diagram

```mermaid
flowchart TB
    subgraph Frontend ["Hub Frontend (React 18)"]
        chat[Chat Panel<br/>In-memory session]
        tracker[Node Tracker<br/>Current + 5 recent]
        feed[Observability Feed<br/>Last 50 entries]
        archive[Report Archive<br/>30-day retention]
    end
    
    subgraph Backend ["Hub Backend (FastAPI)"]
        api[FastAPI<br/>REST + SSE]
        graph[LangGraph Engine<br/>StateGraph]
        pool[MCP Client Pool<br/>Exp. backoff reconnect]
        pdf[PDF Generator<br/>xhtml2pdf A4]
    end
    
    subgraph Agents ["Tri-Agent Workflow (60s timeout each)"]
        dg[Data Gathering Agent<br/>Intent extraction + tool calls]
        an[Analysis Agent<br/>Validation + retry logic]
        rc[Report Compiler Agent<br/>Markdown generation]
    end
    
    subgraph MCPConnections ["MCP Connections (32 tools)"]
        c1[Local - Stdio<br/>5 tools]
        c2[Salesforce - SSE<br/>7 tools]
        c3[SAP - SSE<br/>7 tools]
        c4[Workday - SSE<br/>6 tools]
        c5[Jira - SSE<br/>7 tools]
    end
    
    chat --> api
    api --> graph
    graph --> dg --> pool
    graph --> an --> pool
    graph --> rc --> pdf
    pool --> c1
    pool --> c2
    pool --> c3
    pool --> c4
    pool --> c5
    api -->|SSE| tracker
    api -->|SSE| feed
    api --> archive
```

### 2.3 Key Technical Decisions

| Decision | Choice | Rationale | Alternatives Considered |
|----------|--------|-----------|------------------------|
| Agent Orchestration | LangGraph StateGraph | Stateful workflows, conditional routing, built-in retry | Raw LangChain (no state), CrewAI (less control) |
| MCP Client Pool | Custom async pool with health tracking | Supports degraded mode, exponential backoff | Single client (no fault tolerance) |
| PDF Generation | xhtml2pdf + Jinja2 | Pure Python, no native deps (WeasyPrint requires GTK3 — not available on Windows), A4 standard | WeasyPrint (native GTK3 dep, Windows-incompatible), ReportLab (complex), wkhtmltopdf (external dep) |
| Real-time Updates | Server-Sent Events | Simple, unidirectional, built into FastAPI | WebSocket (overkill), Polling (latency) |
| Chat Persistence | In-memory per session | Demo simplicity, no auth needed | Database (requires auth), localStorage (security) |

---

## 3. Technology Stack

### 3.1 Backend

| Component | Technology | Version | Purpose |
|-----------|------------|---------|---------|
| Framework | FastAPI | ≥0.111 | REST/SSE API |
| Orchestration | LangGraph | ≥0.2 | Stateful agent graph |
| LLM Client | langchain-openai | ≥0.1 | Azure OpenAI GPT-4o |
| MCP Client | mcp, fastmcp | 3.4.x | Protocol client — FastMCP 3.4.3 installed |
| PDF | xhtml2pdf | ≥0.2 | HTML to PDF (A4 Portrait, pure Python) |
| Templates | Jinja2 | ≥3.1 | Markdown report templates + HTML for PDF |
| Database | asyncpg | ≥0.29 | PostgreSQL async driver |
| ORM | SQLAlchemy | ≥2.0 | Async ORM |
| HTTP Client | httpx | ≥0.27 | Async HTTP for health checks |
| Validation | Pydantic | ≥2.0 | Input/output schemas |

### 3.2 Frontend

| Component | Technology | Version | Purpose |
|-----------|------------|---------|---------|
| Framework | React | 18 | UI framework |
| Language | TypeScript | 5 | Type safety |
| Styling | Tailwind CSS | 3 | Utility classes |
| State | TanStack Query | 5 | Server state + SSE |
| Build | Vite | 5 | Fast HMR |
| Icons | Lucide React | latest | Consistent iconography |

### 3.3 Infrastructure

| Component | Technology | Purpose |
|-----------|------------|---------|
| Database | PostgreSQL 16 | Report archive, hub schema |
| Tracing | OpenTelemetry | Distributed traces |
| Export | Azure App Insights | Trace aggregation |

---

## 4. Data Model

### 4.1 Database Schema

```sql
-- Hub schema for report archival
CREATE SCHEMA IF NOT EXISTS hub;

-- Report archive table
CREATE TABLE hub.report_archive (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    filename VARCHAR(255) NOT NULL,
    intent VARCHAR(50) NOT NULL,
    trace_id VARCHAR(64) NOT NULL,
    pdf_path VARCHAR(500) NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    
    CONSTRAINT chk_intent CHECK (intent IN ('read_report', 'write_update', 'mixed'))
);

-- Index for listing and cleanup
CREATE INDEX idx_report_archive_created_at ON hub.report_archive(created_at DESC);
CREATE INDEX idx_report_archive_expires_at ON hub.report_archive(expires_at);
CREATE INDEX idx_report_archive_trace_id ON hub.report_archive(trace_id);
```

### 4.2 Entity Relationships

```mermaid
erDiagram
    REPORT_ARCHIVE {
        uuid id PK
        string filename
        string intent
        string trace_id
        string pdf_path
        int file_size_bytes
        jsonb metadata
        timestamptz created_at
        timestamptz expires_at
    }
    
    GRAPH_STATE {
        list messages
        string intent
        string active_agent
        list tool_outputs
        list operation_statuses
        dict validation_results
        bool cross_system_dependencies_met
        string markdown_report
        bytes pdf_bytes
        dict report_metadata
        string trace_id
        list span_ids
        list node_execution_log
        int retry_count
    }
    
    OPERATION_STATUS {
        string system
        string tool_name
        string operation
        bool success
        string error_message
    }
    
    GRAPH_STATE ||--o{ OPERATION_STATUS : contains
```

### 4.3 Data Migration Strategy

No existing data to migrate. Schema created via Alembic migration on first deployment.

---

## 5. API Design

### 5.1 Endpoints

| Method | Path | Description | Request | Response |
|--------|------|-------------|---------|----------|
| POST | `/api/chat` | Submit chat message | `{ message: string }` | SSE stream of events |
| GET | `/api/graph/events` | Subscribe to graph events | - | SSE stream |
| GET | `/api/reports` | List archived reports | `?page=1&limit=20` | `{ reports: Report[], total: int }` |
| GET | `/api/reports/{id}/download` | Download PDF | - | `application/pdf` |
| GET | `/api/traces/{trace_id}` | Get execution log | - | `{ entries: LogEntry[] }` |
| GET | `/api/health` | Health + MCP status | - | `{ status, mcp_servers: {...} }` |

### 5.2 SSE Event Types

```typescript
// Graph node transition
{ type: "node_start", node: string, timestamp: string }
{ type: "node_end", node: string, duration_ms: number }

// Tool execution
{ type: "tool_call", tool: string, system: string, args: object }
{ type: "tool_result", tool: string, success: boolean, duration_ms: number }
{ type: "tool_error", tool: string, error: string }  // Red highlight in UI

// Agent messages
{ type: "agent_message", agent: string, content: string }
{ type: "clarification_needed", question: string }

// MCP status
{ type: "mcp_warning", system: string, message: string }  // ⚠️ inline warning

// Report
{ type: "report_ready", report_id: string, download_url: string }
```

### 5.3 Health Response Schema

```json
{
  "status": "ok" | "degraded",
  "mcp_servers": {
    "local": { "connected": true, "tools": 5 },
    "salesforce": { "connected": true, "tools": 7 },
    "sap": { "connected": false, "tools": 0, "error": "Connection refused" },
    "workday": { "connected": true, "tools": 6 },
    "jira": { "connected": true, "tools": 7 }
  },
  "total_tools_available": 25,
  "total_tools_expected": 32
}
```

---

## 6. Component Design

### 6.1 MCPClientPool

**Responsibility:** Manage persistent connections to 5 MCP servers with graceful degradation and exponential backoff reconnection.

**Interface:**

```python
from typing import Optional
from dataclasses import dataclass
from enum import Enum

class ConnectionStatus(Enum):
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    RECONNECTING = "reconnecting"

@dataclass
class ServerHealth:
    status: ConnectionStatus
    tools_available: int
    last_error: Optional[str] = None
    reconnect_attempt: int = 0
    next_reconnect_at: Optional[float] = None

class MCPClientPool:
    """Manages persistent connections to all MCP servers."""
    
    def __init__(self, config: PoolConfig):
        self.clients: dict[str, MCPClient] = {}
        self.tool_registry: dict[str, ToolDefinition] = {}
        self.health: dict[str, ServerHealth] = {}
        self._reconnect_tasks: dict[str, asyncio.Task] = {}
    
    async def initialize(self) -> None:
        """Connect to all servers, start with available (degraded mode OK)."""
        ...
    
    async def call_tool(
        self, 
        name: str, 
        args: dict,
        trace_context: Optional[dict] = None
    ) -> dict:
        """Route tool call to appropriate client. Raises ToolDisabledError if unavailable."""
        ...
    
    def get_health(self) -> dict[str, ServerHealth]:
        """Return health status of all servers."""
        ...
    
    async def _reconnect_with_backoff(self, server: str) -> None:
        """Exponential backoff: 1s, 2s, 4s, 8s... max 60s."""
        ...
```

**Dependencies:**
- `mcp` client library
- `fastmcp` for Stdio spawning
- `httpx` for SSE connections
- `opentelemetry` for trace propagation

### 6.2 LangGraph StateGraph

**Responsibility:** Orchestrate tri-agent workflow with conditional routing and retry logic.

**Interface:**

```python
from typing import TypedDict, Annotated, Literal, Optional
from langgraph.graph import StateGraph, add_messages

class OperationStatus(TypedDict):
    system: str
    tool_name: str
    operation: str
    success: bool
    error_message: Optional[str]

class GraphState(TypedDict):
    messages: Annotated[list, add_messages]
    intent: Literal["read_report", "write_update", "mixed", "clarification_needed"]
    active_agent: str
    tool_outputs: list[dict]
    operation_statuses: list[OperationStatus]
    validation_results: dict
    cross_system_dependencies_met: bool
    markdown_report: Optional[str]
    pdf_bytes: Optional[bytes]
    report_metadata: Optional[dict]
    trace_id: str
    span_ids: list[str]
    node_execution_log: list[dict]  # Max 6 entries (current + 5 recent)
    retry_count: int  # Max 3

def build_graph(pool: MCPClientPool) -> StateGraph:
    """Build the tri-agent workflow graph."""
    graph = StateGraph(GraphState)
    
    graph.add_node("ingest", ingest_and_classify)
    graph.add_node("data_gathering", data_gathering_agent)
    graph.add_node("analysis", analysis_agent)
    graph.add_node("report_compiler", report_compiler_agent)
    graph.add_node("clarification", ask_for_clarification)
    graph.add_node("error_summary", generate_partial_result)
    
    graph.add_conditional_edges("ingest", route_after_ingest)
    graph.add_conditional_edges("analysis", route_after_analysis)
    
    return graph.compile()
```

### 6.3 Data Gathering Agent

**Responsibility:** Extract user intent, map to MCP tools, execute tool calls with 60s timeout.

**Interface:**

```python
async def data_gathering_agent(
    state: GraphState,
    pool: MCPClientPool,
    llm: ChatOpenAI
) -> GraphState:
    """
    1. Analyze user message for intent
    2. If ambiguous, set intent="clarification_needed" and return
    3. Map intent to required MCP tools
    4. Execute tools (respecting disabled tools)
    5. Populate tool_outputs and operation_statuses
    """
    ...
```

### 6.4 Analysis Agent

**Responsibility:** Validate tool outputs, verify write operations via read-back, manage retry logic.

**Interface:**

```python
async def analysis_agent(
    state: GraphState,
    pool: MCPClientPool,
    llm: ChatOpenAI
) -> GraphState:
    """
    1. Validate tool_outputs structure and content
    2. For write operations: execute read-back verification
    3. Check cross-system dependencies
    4. If validation fails and retry_count < 3: increment retry
    5. If retry_count >= 3: mark for partial results
    6. Populate validation_results
    """
    ...
```

### 6.5 Report Compiler Agent

**Responsibility:** Generate Markdown report from validated data, convert to PDF.

**Interface:**

```python
async def report_compiler_agent(
    state: GraphState,
    llm: ChatOpenAI,
    pdf_generator: PDFGenerator
) -> GraphState:
    """
    1. Use LLM to structure tool_outputs into narrative
    2. Render Jinja2 template with data
    3. Convert Markdown → HTML → PDF (A4 Portrait)
    4. Generate filename: report_{timestamp}_{intent}.pdf
    5. Archive to hub.report_archive with 30-day expiry
    """
    ...
```

### 6.6 PDFGenerator

**Responsibility:** Convert Markdown to PDF via xhtml2pdf (pure Python, no native deps).

**Interface:**

```python
from pathlib import Path
from datetime import datetime

class PDFGenerator:
    def __init__(self, template_dir: Path, output_dir: Path):
        self.template_dir = template_dir
        self.output_dir = output_dir
        self.jinja_env = Environment(loader=FileSystemLoader(template_dir))
    
    async def generate(
        self,
        markdown_content: str,
        intent: str,
        trace_id: str,
        metadata: dict
    ) -> tuple[bytes, str]:
        """
        Returns (pdf_bytes, filename).
        Filename format: report_{YYYYMMDD_HHMMSS}_{intent}.pdf
        """
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"report_{timestamp}_{intent}.pdf"
        ...
        return pdf_bytes, filename
```

---

## 7. Security Considerations

| Concern | Mitigation |
|---------|------------|
| Secrets exposure | Azure Key Vault (prod), `.env` (dev only, gitignored) |
| Input validation | All API inputs validated via Pydantic models |
| SQL injection | SQLAlchemy ORM with parameterized queries |
| CORS | Explicit origins configured per environment |
| MCP server auth | Not required (same VNet/localhost, per spec Non-Goals) |
| PDF content injection | Jinja2 autoescape enabled for HTML |
| SSE hijacking | Session-based event filtering |

---

## 8. Observability Plan

### 8.1 Traces

| Span | Attributes | Purpose |
|------|------------|---------|
| `hub.chat.request` | `message_length`, `session_id` | Root span for chat |
| `hub.graph.execute` | `intent`, `node_count` | Graph execution |
| `hub.agent.{name}` | `tool_count`, `duration_ms` | Per-agent span |
| `hub.mcp.tool_call` | `tool`, `system`, `success` | Tool invocation |
| `hub.pdf.generate` | `intent`, `file_size` | PDF generation |

### 8.2 Metrics

| Metric | Type | Description |
|--------|------|-------------|
| `hub.chat.latency_ms` | Histogram | End-to-end chat response time |
| `hub.agent.timeout_count` | Counter | Agent timeout occurrences |
| `hub.mcp.connection_status` | Gauge | Per-server connection state |
| `hub.mcp.reconnect_attempts` | Counter | Reconnection attempts |
| `hub.reports.generated` | Counter | Reports created |

### 8.3 Logs

| Level | When |
|-------|------|
| INFO | Agent transitions, tool calls, report generation |
| WARNING | MCP reconnection, partial results, disabled tools |
| ERROR | Agent timeout, validation exhausted, PDF failure |

---

## 9. Testing Strategy

### 9.1 Unit Tests

- GraphState transitions and routing logic
- Markdown template rendering
- PDF generation (mocked xhtml2pdf / pisa)
- Exponential backoff calculation
- Intent classification
- **Coverage target: 80%**

### 9.2 Integration Tests

- Full graph execution with mock MCP pool
- API endpoint responses (FastAPI TestClient)
- SSE event streaming
- Report archival and retrieval
- **Test database: Separate `hub_test` schema**

### 9.3 Contract Tests

- MCP tool call/response format
- SSE event schema validation
- API response schemas

### 9.4 Test File Location

```
apps/hub-backend/
└── tests/
    ├── unit/
    │   ├── test_graph_state.py
    │   ├── test_agents.py
    │   ├── test_pdf_generator.py
    │   └── test_mcp_pool.py
    ├── integration/
    │   ├── test_api_chat.py
    │   ├── test_api_reports.py
    │   └── test_graph_execution.py
    └── conftest.py
```

---

## 10. Implementation Phases

### Phase 0: Setup
- Create `apps/hub-backend/` structure
- Configure PostgreSQL `hub` schema migration
- Set up OpenTelemetry instrumentation
- Create base Pydantic schemas

### Phase 1: MCP Client Pool
- Implement `MCPClientPool` with health tracking
- Stdio spawning for local server
- SSE connections for 4 remote servers
- Exponential backoff reconnection
- Tool registry population

### Phase 2: LangGraph Core
- Define `GraphState` TypedDict
- Implement graph builder with 3 agent nodes
- Add conditional routing logic
- Implement 60s timeout per agent
- Add retry logic (max 3)

### Phase 3: Agents Implementation
- Data Gathering Agent with intent extraction
- Clarification flow for ambiguous intent
- Analysis Agent with validation
- Report Compiler Agent with Markdown generation

### Phase 4: PDF Pipeline
- Jinja2 report templates
- xhtml2pdf integration (A4 Portrait, pure Python)
- Report archival to PostgreSQL
- 30-day retention cleanup job

### Phase 5: API Layer
- `/api/chat` with SSE streaming
- `/api/graph/events` real-time feed
- `/api/reports` CRUD
- `/api/health` with MCP status

### Phase 6: Frontend Dashboard
- Chat panel component
- Node tracker (current + 5 recent)
- Observability feed (50 entries, red errors)
- Report archive with downloads
- Inline warnings for MCP failures

### Phase 7: Integration & Polish
- End-to-end testing
- Error handling polish
- Performance optimization
- Documentation

---

## 11. Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| MCP server unavailable at demo | Medium | High | Degraded mode design, health dashboard |
| Agent timeout on complex queries | Medium | Medium | 60s timeout, partial results fallback |
| PDF generation memory spike | Low | Medium | Async generation, size limits |
| SSE connection drops | Medium | Low | Auto-reconnect in frontend |
| LLM rate limiting | Low | High | Retry with exponential backoff |
| Trace context lost across hops | Medium | Medium | Contract tests, `_meta` propagation |

---

## 12. Dependencies & Blockers

### 12.1 Technical Dependencies

| Dependency | Status | Notes |
|------------|--------|-------|
| 003-mcp-servers | Required | Must be complete for tool calls |
| 002-simulated-products | Required | Backend APIs for MCP servers |
| Azure OpenAI GPT-4o | Required | LLM for agents |
| PostgreSQL database | Required | Report archival |

### 12.2 External Dependencies

- Azure OpenAI API access (configured via environment)
- Docker for local development

### 12.3 Known Blockers

- None identified. All dependencies are internal or already available.

---

## Plan Review Checklist

- [x] Plan aligns with project constitution
- [x] All spec requirements are addressed
- [x] All clarifications (2026-06-22) incorporated
- [x] Architecture is documented with Mermaid diagrams
- [x] API contracts are defined
- [x] Data model is specified
- [x] Security considerations addressed
- [x] Observability plan is complete
- [x] Testing strategy is clear
- [x] Implementation phases defined
- [x] Risks are identified and mitigated

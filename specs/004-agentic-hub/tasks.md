# Agentic AI Hub - Task Breakdown

**Feature ID:** 004-agentic-hub  
**Spec Reference:** [spec.md](./spec.md)  
**Plan Reference:** [plan.md](./plan.md)  
**Status:** [DONE]  
**Created:** 2026-06-22  
**Updated:** 2026-06-22

---

## Task Legend

- `[ ]` - Not started
- `[~]` - In progress
- `[x]` - Completed
- `[P]` - Can run in parallel with adjacent `[P]` tasks
- `(depends on T###)` - Has explicit dependency

---

## Phase 0: Project Setup

### Checkpoint: Backend scaffolding complete, can run `uvicorn main:app`

#### T001: Create Hub Backend Project Structure
- **File(s):** `apps/hub-backend/`
- **Description:** Scaffold the FastAPI backend project with proper directory structure
- **Acceptance:** Project structure matches plan, `main.py` starts without errors
- [ ] Create `apps/hub-backend/` directory
- [ ] Create `main.py` with FastAPI app skeleton
- [ ] Create `requirements.txt` with all backend dependencies
- [ ] Create `settings.py` with Pydantic Settings (env vars)
- [ ] Create subdirectories: `graph/`, `agents/`, `mcp_clients/`, `report/`, `routers/`
- [ ] Create `__init__.py` files for all packages

#### T002: Configure Database and Models `(depends on T001)`
- **File(s):** `apps/hub-backend/database.py`, `apps/hub-backend/models.py`
- **Description:** Set up async SQLAlchemy with PostgreSQL for hub schema
- **Acceptance:** Can connect to database and create tables
- [ ] Create `database.py` with async engine and session factory
- [ ] Create `models.py` with `ReportArchive` SQLAlchemy model
- [ ] Add hub schema isolation (`__table_args__ = {"schema": "hub"}`)
- [ ] Create Alembic migration for `hub.report_archive` table

#### T003: Create Pydantic Schemas `[P]` `(depends on T001)`
- **File(s):** `apps/hub-backend/schemas.py`
- **Description:** Define all Pydantic models for API requests/responses
- **Acceptance:** All schemas validate correctly
- [ ] Create `ChatRequest` schema
- [ ] Create `ReportArchiveCreate` and `ReportArchiveResponse` schemas
- [ ] Create `ReportMetadata` schema
- [ ] Create `HealthResponse` and `MCPServerStatus` schemas
- [ ] Create SSE event schemas (BaseSSEEvent and variants)

#### T004: Set Up OpenTelemetry Instrumentation `[P]` `(depends on T001)`
- **File(s):** `apps/hub-backend/telemetry.py`
- **Description:** Configure OpenTelemetry for distributed tracing
- **Acceptance:** Traces appear in console/exporter when API is called
- [ ] Create `telemetry.py` with tracer provider setup
- [ ] Configure Azure Monitor exporter (conditional on env)
- [ ] Create helper functions for span creation
- [ ] Add FastAPI middleware instrumentation
- [ ] Add httpx instrumentation

---

## User Story 1: US-004-01 MCP Host Connection

### Checkpoint: Hub connects to all 5 MCP servers, `/api/health` shows connection status

#### T005: Define MCP Client Types `(depends on T003)`
- **File(s):** `apps/hub-backend/mcp_clients/types.py`
- **Description:** Create type definitions for MCP client pool
- **Acceptance:** All types pass mypy checks
- [ ] Create `ConnectionStatus` enum
- [ ] Create `ServerHealth` dataclass
- [ ] Create `ToolDefinition` dataclass
- [ ] Create `PoolHealth` dataclass with `status` property
- [ ] Create `PoolConfig` for server URLs and timeouts

#### T006: Implement Stdio Client for Local MCP `(depends on T005)`
- **File(s):** `apps/hub-backend/mcp_clients/local_client.py`
- **Description:** Create client that spawns local MCP server as subprocess
- **Acceptance:** Can spawn local server and call `local__ping` tool
- [ ] Create `LocalMCPClient` class
- [ ] Implement subprocess spawning with `asyncio.create_subprocess_exec`
- [ ] Implement JSON-RPC message send/receive over stdin/stdout
- [ ] Implement `list_tools()` to discover available tools
- [ ] Implement `call_tool(name, args, trace_context)` with `_meta` propagation
- [ ] Implement graceful shutdown

#### T007: Implement SSE Client for Remote MCP `[P]` `(depends on T005)`
- **File(s):** `apps/hub-backend/mcp_clients/sse_client.py`
- **Description:** Create SSE-based client for remote MCP servers
- **Acceptance:** Can connect to SSE server and call tools
- [ ] Create `SSEMCPClient` class
- [ ] Implement SSE connection using httpx with async streaming
- [ ] Implement tool discovery via MCP protocol
- [ ] Implement `call_tool()` with traceparent header propagation
- [ ] Handle connection errors gracefully

#### T008: Implement Exponential Backoff Reconnection `(depends on T007)`
- **File(s):** `apps/hub-backend/mcp_clients/reconnect.py`
- **Description:** Add reconnection logic with exponential backoff (1s → 60s max)
- **Acceptance:** Disconnected server reconnects automatically with backoff
- [ ] Create `ReconnectionManager` class
- [ ] Implement exponential backoff calculation (1s, 2s, 4s, 8s... max 60s)
- [ ] Implement background reconnection task
- [ ] Update `ServerHealth` with reconnect attempt tracking
- [ ] Add reconnection event logging

#### T009: Implement MCP Client Pool `(depends on T006, T007, T008)`
- **File(s):** `apps/hub-backend/mcp_clients/pool.py`
- **Description:** Create pool managing all 5 MCP client connections
- **Acceptance:** Pool initializes all clients, handles degraded mode
- [ ] Create `MCPClientPool` class
- [ ] Implement `initialize()` - connect to all servers (degraded mode OK)
- [ ] Implement `call_tool(name, args, trace_context)` - route to correct client
- [ ] Implement `get_health()` - return all server health statuses
- [ ] Build tool registry from all connected servers
- [ ] Mark unavailable tools as disabled
- [ ] Implement `shutdown()` for graceful cleanup

#### T010: Create Health API Endpoint `(depends on T009)`
- **File(s):** `apps/hub-backend/routers/health.py`
- **Description:** Expose `/api/health` endpoint with MCP status
- **Acceptance:** Endpoint returns status, per-server health, tool counts
- [ ] Create `health.py` router
- [ ] Implement `GET /api/health` endpoint
- [ ] Return `status: "ok" | "degraded" | "down"` based on connections
- [ ] Include per-server connection status and tool counts
- [ ] Include `total_tools_available` and `total_tools_expected`

#### T011: Write MCP Client Pool Tests `(depends on T009)`
- **File(s):** `apps/hub-backend/tests/unit/test_mcp_pool.py`
- **Description:** Unit tests for MCP client pool
- **Acceptance:** Tests pass with >80% coverage
- [ ] Test pool initialization with all servers available
- [ ] Test degraded mode when servers unavailable
- [ ] Test tool routing to correct client
- [ ] Test exponential backoff calculation
- [ ] Test health status aggregation

---

## User Story 2: US-004-02 Tri-Agent Workflow

### Checkpoint: Graph executes all 3 agents, retry logic works, timeout enforced

#### T012: Define GraphState TypedDict `(depends on T003)`
- **File(s):** `apps/hub-backend/graph/state.py`
- **Description:** Create the GraphState with all required fields
- **Acceptance:** State validates correctly, can be passed between nodes
- [ ] Create `OperationStatus` TypedDict
- [ ] Create `NodeLogEntry` TypedDict
- [ ] Create `GraphState` TypedDict with all 15 fields
- [ ] Create `create_initial_state()` factory function

#### T013: Implement Intent Classification `(depends on T012)`
- **File(s):** `apps/hub-backend/graph/classifier.py`
- **Description:** LLM-based intent extraction from user messages
- **Acceptance:** Correctly classifies read_report, write_update, mixed, or clarification_needed
- [ ] Create intent classification prompt template
- [ ] Implement `classify_intent(message, llm)` function
- [ ] Handle ambiguous messages (return `clarification_needed`)
- [ ] Add structured output parsing

#### T014: Implement Data Gathering Agent `(depends on T012, T013, T009)`
- **File(s):** `apps/hub-backend/agents/data_gathering.py`
- **Description:** First agent that extracts intent and calls MCP tools
- **Acceptance:** Agent calls correct tools based on intent
- [ ] Create `data_gathering_agent(state, pool, llm)` function
- [ ] Implement intent-to-tools mapping
- [ ] Execute tool calls via MCP pool
- [ ] Handle disabled tools gracefully (add warnings)
- [ ] Populate `tool_outputs` and `operation_statuses`
- [ ] Implement 60s timeout with asyncio.wait_for

#### T015: Implement Analysis Agent `(depends on T014)`
- **File(s):** `apps/hub-backend/agents/analysis.py`
- **Description:** Second agent that validates tool outputs
- **Acceptance:** Agent validates data, triggers retry on failures
- [ ] Create `analysis_agent(state, pool, llm)` function
- [ ] Validate tool_outputs structure and content
- [ ] For write operations: execute read-back verification
- [ ] Check cross-system dependencies
- [ ] Implement retry logic (increment retry_count if < 3)
- [ ] Mark for partial results if retry_count >= 3
- [ ] Implement 60s timeout

#### T016: Implement Report Compiler Agent `(depends on T015)`
- **File(s):** `apps/hub-backend/agents/report_compiler.py`
- **Description:** Third agent that generates Markdown report
- **Acceptance:** Agent produces well-structured Markdown from tool outputs
- [ ] Create `report_compiler_agent(state, llm, pdf_generator)` function
- [ ] Use LLM to structure tool_outputs into narrative
- [ ] Render Jinja2 template with data
- [ ] Populate `markdown_report` in state
- [ ] Implement 60s timeout

#### T017: Implement Clarification Node `(depends on T012)`
- **File(s):** `apps/hub-backend/graph/clarification.py`
- **Description:** Handle ambiguous intent by asking user for clarification
- **Acceptance:** Returns clarification question to user
- [ ] Create `ask_for_clarification(state)` function
- [ ] Generate appropriate clarification question
- [ ] Update state with clarification message

#### T018: Implement Error Summary Node `(depends on T012)`
- **File(s):** `apps/hub-backend/graph/error_handler.py`
- **Description:** Generate partial results when retries exhausted
- **Acceptance:** Returns available data with clear warnings
- [ ] Create `generate_partial_result(state)` function
- [ ] Collect successful tool outputs
- [ ] Generate warning messages for failed operations
- [ ] Create partial Markdown report

#### T019: Build StateGraph with Routing `(depends on T014, T015, T016, T017, T018)`
- **File(s):** `apps/hub-backend/graph/graph_builder.py`, `apps/hub-backend/graph/router.py`
- **Description:** Assemble complete LangGraph workflow with conditional edges
- **Acceptance:** Graph executes correct flow based on intent and validation results
- [ ] Create `build_graph(pool)` function in graph_builder.py
- [ ] Add all 6 nodes (ingest, data_gathering, analysis, report_compiler, clarification, error_summary)
- [ ] Implement `route_after_ingest()` - branch on intent
- [ ] Implement `route_after_analysis()` - branch on validation/retry
- [ ] Set entry point and compile graph

#### T020: Write Agent Unit Tests `(depends on T019)`
- **File(s):** `apps/hub-backend/tests/unit/test_agents.py`, `apps/hub-backend/tests/unit/test_graph_state.py`
- **Description:** Unit tests for agents and graph routing
- **Acceptance:** Tests pass with >80% coverage
- [ ] Test intent classification
- [ ] Test data gathering with mock MCP pool
- [ ] Test analysis validation logic
- [ ] Test retry count increment
- [ ] Test graph routing conditions
- [ ] Test timeout behavior

---

## User Story 3: US-004-03 PDF Report Generation

### Checkpoint: PDF generated from Markdown, archived to database, downloadable

#### T021: Create Jinja2 Report Templates `(depends on T001)`
- **File(s):** `apps/hub-backend/report/templates/`
- **Description:** Create Markdown/HTML templates for reports
- **Acceptance:** Templates render correctly with sample data
- [ ] Create `report/templates/` directory
- [ ] Create `base_report.html` template with CSS styling
- [ ] Create `read_report.md.j2` template
- [ ] Create `write_update.md.j2` template
- [ ] Create `mixed.md.j2` template
- [ ] Add A4 Portrait page styling in CSS

#### T022: Implement Markdown Builder `(depends on T021)`
- **File(s):** `apps/hub-backend/report/markdown_builder.py`
- **Description:** Build Markdown content from tool outputs using Jinja2
- **Acceptance:** Generates well-formatted Markdown with all data
- [ ] Create `MarkdownBuilder` class
- [ ] Implement template selection based on intent
- [ ] Implement data transformation for template context
- [ ] Add trace ID to report footer
- [ ] Handle partial data with warnings

#### T023: Implement PDF Generator `(depends on T022)`
- **File(s):** `apps/hub-backend/report/pdf_generator.py`
- **Description:** Convert Markdown to PDF using WeasyPrint
- **Acceptance:** Generates valid A4 PDF from Markdown
- [ ] Create `PDFGenerator` class
- [ ] Implement Markdown → HTML conversion
- [ ] Implement HTML → PDF via WeasyPrint
- [ ] Set A4 Portrait page size
- [ ] Generate filename: `report_{timestamp}_{intent}.pdf`
- [ ] Return (pdf_bytes, filename) tuple

#### T024: Implement Report Archival `(depends on T023, T002)`
- **File(s):** `apps/hub-backend/report/archive.py`
- **Description:** Save PDF to filesystem and metadata to database
- **Acceptance:** Reports persisted with 30-day expiry
- [ ] Create `ReportArchiver` class
- [ ] Implement `archive(pdf_bytes, filename, intent, trace_id, metadata)` method
- [ ] Save PDF to `reports/` directory
- [ ] Insert record into `hub.report_archive`
- [ ] Set `expires_at` to NOW() + 30 days
- [ ] Return download URL

#### T025: Create Reports API Endpoints `(depends on T024)`
- **File(s):** `apps/hub-backend/routers/reports.py`
- **Description:** Expose report listing and download endpoints
- **Acceptance:** Can list and download archived reports
- [ ] Create `reports.py` router
- [ ] Implement `GET /api/reports` with pagination
- [ ] Implement `GET /api/reports/{id}/download` returning PDF
- [ ] Handle 404 for missing reports
- [ ] Add proper Content-Type headers

#### T026: Implement Report Cleanup Job `(depends on T024)`
- **File(s):** `apps/hub-backend/report/cleanup.py`
- **Description:** Delete expired reports (30-day retention)
- **Acceptance:** Expired reports deleted from filesystem and database
- [ ] Create `cleanup_expired_reports()` async function
- [ ] Query for reports where `expires_at < NOW()`
- [ ] Delete PDF files from filesystem
- [ ] Delete database records
- [ ] Return count of deleted reports
- [ ] Add startup scheduling (or cron endpoint)

#### T027: Write PDF Pipeline Tests `(depends on T023, T024)`
- **File(s):** `apps/hub-backend/tests/unit/test_pdf_generator.py`
- **Description:** Unit tests for PDF generation
- **Acceptance:** Tests pass, PDF structure validated
- [ ] Test Markdown template rendering
- [ ] Test PDF generation (mock WeasyPrint)
- [ ] Test filename format
- [ ] Test report archival
- [ ] Test cleanup job

---

## User Story 4: US-004-04 Real-Time Dashboard

### Checkpoint: Dashboard shows chat, node tracker, observability feed, report archive

#### T028: Create Chat API Endpoint `(depends on T019, T024)`
- **File(s):** `apps/hub-backend/routers/chat.py`
- **Description:** Expose `/api/chat` endpoint with SSE streaming
- **Acceptance:** Chat messages trigger graph execution, SSE events stream
- [ ] Create `chat.py` router
- [ ] Implement `POST /api/chat` endpoint
- [ ] Create graph execution task
- [ ] Stream SSE events during execution (node_start, tool_call, etc.)
- [ ] Include report download URL in final response
- [ ] Handle errors gracefully

#### T029: Create Graph Events SSE Endpoint `(depends on T019)`
- **File(s):** `apps/hub-backend/routers/events.py`
- **Description:** Expose `/api/graph/events` SSE endpoint
- **Acceptance:** Frontend can subscribe to real-time graph events
- [ ] Create `events.py` router
- [ ] Implement `GET /api/graph/events` SSE endpoint
- [ ] Create event queue for broadcasting
- [ ] Send node transitions, tool calls, and completions
- [ ] Handle client disconnection gracefully

#### T030: Create Traces API Endpoint `(depends on T004)`
- **File(s):** `apps/hub-backend/routers/traces.py`
- **Description:** Expose `/api/traces/{trace_id}` for execution logs
- **Acceptance:** Can retrieve execution log by trace ID
- [ ] Create `traces.py` router
- [ ] Implement `GET /api/traces/{trace_id}` endpoint
- [ ] Return node execution log entries
- [ ] Include tool call details

#### T031: Register All Routers in Main App `(depends on T010, T025, T028, T029, T030)`
- **File(s):** `apps/hub-backend/main.py`
- **Description:** Wire up all routers and startup events
- **Acceptance:** All endpoints accessible, MCP pool initializes on startup
- [ ] Import and include all routers
- [ ] Add startup event for MCP pool initialization
- [ ] Add shutdown event for cleanup
- [ ] Configure CORS middleware
- [ ] Add OpenTelemetry middleware

#### T032: Create Hub Frontend Project Structure `[P]` `(depends on T001)`
- **File(s):** `apps/hub-frontend/`
- **Description:** Scaffold React + TypeScript + Vite frontend
- **Acceptance:** `npm run dev` starts development server
- [ ] Create `apps/hub-frontend/` with Vite
- [ ] Configure TypeScript strict mode
- [ ] Install dependencies (React 18, TanStack Query, Tailwind, Lucide)
- [ ] Configure Tailwind CSS
- [ ] Create `src/` structure: `components/`, `hooks/`, `api/`, `types/`

#### T033: Create TypeScript Types `(depends on T032)`
- **File(s):** `apps/hub-frontend/src/types/`
- **Description:** Define TypeScript interfaces matching backend schemas
- **Acceptance:** All types match API contracts
- [ ] Create `api.ts` with API response types
- [ ] Create `events.ts` with SSE event types
- [ ] Create `state.ts` with UI state types

#### T034: Create API Client and SSE Hook `(depends on T033)`
- **File(s):** `apps/hub-frontend/src/api/`, `apps/hub-frontend/src/hooks/`
- **Description:** Create API client and custom hooks for data fetching
- **Acceptance:** Can fetch data and subscribe to SSE
- [ ] Create `api/client.ts` with fetch wrapper
- [ ] Create `api/chat.ts` for chat endpoint
- [ ] Create `api/reports.ts` for reports endpoint
- [ ] Create `api/health.ts` for health endpoint
- [ ] Create `hooks/useSSE.ts` for SSE subscription
- [ ] Create `hooks/useGraphEvents.ts` for graph event handling

#### T035: Implement Chat Panel Component `(depends on T034)`
- **File(s):** `apps/hub-frontend/src/components/ChatPanel.tsx`
- **Description:** Chat interface with message history (in-memory)
- **Acceptance:** Can send messages, see responses with streaming
- [ ] Create `ChatPanel.tsx` component
- [ ] Implement message list with user/assistant styling
- [ ] Implement input form with submit
- [ ] Show loading state during graph execution
- [ ] Handle clarification requests
- [ ] Clear session on page refresh (in-memory)

#### T036: Implement Node Tracker Component `(depends on T034)`
- **File(s):** `apps/hub-frontend/src/components/NodeTracker.tsx`
- **Description:** Visual display of graph node execution state
- **Acceptance:** Shows current node + last 5 completed states
- [ ] Create `NodeTracker.tsx` component
- [ ] Display current active node with highlight
- [ ] Show last 5 completed node states
- [ ] Add animation for node transitions
- [ ] Show duration for completed nodes

#### T037: Implement Observability Feed Component `(depends on T034)`
- **File(s):** `apps/hub-frontend/src/components/ObservabilityFeed.tsx`
- **Description:** Tool execution log display with error highlighting
- **Acceptance:** Shows last 50 entries, errors red-highlighted
- [ ] Create `ObservabilityFeed.tsx` component
- [ ] Display tool call entries with system icon
- [ ] Red highlight for `tool_error` events
- [ ] Yellow highlight for `mcp_warning` events (⚠️ inline)
- [ ] Implement FIFO with 50 entry limit
- [ ] Auto-scroll to latest entry

#### T038: Implement Report Archive Component `(depends on T034)`
- **File(s):** `apps/hub-frontend/src/components/ReportArchive.tsx`
- **Description:** List archived reports with download links
- **Acceptance:** Shows report list, can download PDFs
- [ ] Create `ReportArchive.tsx` component
- [ ] Fetch and display report list
- [ ] Show filename, date, intent
- [ ] Add download button linking to API
- [ ] Add pagination

#### T039: Implement Health Status Component `(depends on T034)`
- **File(s):** `apps/hub-frontend/src/components/HealthStatus.tsx`
- **Description:** Display MCP server connection status
- **Acceptance:** Shows per-server status with green/red indicators
- [ ] Create `HealthStatus.tsx` component
- [ ] Poll `/api/health` endpoint
- [ ] Display overall status (ok/degraded/down)
- [ ] Show per-server connection status
- [ ] Display tool counts

#### T040: Create Main Dashboard Layout `(depends on T035, T036, T037, T038, T039)`
- **File(s):** `apps/hub-frontend/src/App.tsx`, `apps/hub-frontend/src/components/Dashboard.tsx`
- **Description:** Assemble all components into dashboard layout
- **Acceptance:** Dashboard renders all 4 panels correctly
- [ ] Create responsive grid layout
- [ ] Position ChatPanel (left, large)
- [ ] Position NodeTracker (right, top)
- [ ] Position ObservabilityFeed (right, middle)
- [ ] Position ReportArchive (right, bottom)
- [ ] Add HealthStatus to header
- [ ] Style with Tailwind CSS

---

## Final Integration & Validation

#### T041: Integration Testing `(depends on T031, T040)`
- **File(s):** `apps/hub-backend/tests/integration/`
- **Description:** Run full integration test suite
- **Acceptance:** All integration tests pass
- [ ] Test chat flow with mock MCP servers
- [ ] Test report generation end-to-end
- [ ] Test SSE event streaming
- [ ] Test degraded mode behavior
- [ ] Verify OpenTelemetry traces appear
- [ ] Test health endpoint accuracy

#### T042: End-to-End Testing `(depends on T041)`
- **File(s):** `apps/hub-backend/tests/integration/test_e2e.py`
- **Description:** Full workflow tests from frontend to MCP
- **Acceptance:** Complete user journeys work
- [ ] Test simple read query flow
- [ ] Test write + verification flow
- [ ] Test partial results on MCP failure
- [ ] Test PDF download flow
- [ ] Test clarification flow

#### T043: Performance Testing `(depends on T042)`
- **File(s):** -
- **Description:** Verify performance requirements met
- **Acceptance:** Response times within spec limits
- [ ] Test simple query < 10 seconds
- [ ] Test agent timeout at 60 seconds
- [ ] Test SSE latency
- [ ] Test PDF generation time

#### T044: Documentation Update `(depends on T031, T040)`
- **File(s):** `apps/hub-backend/README.md`, `apps/hub-frontend/README.md`
- **Description:** Update documentation with setup and usage
- **Acceptance:** Documentation complete and accurate
- [ ] Write backend README with setup instructions
- [ ] Write frontend README with setup instructions
- [ ] Document environment variables
- [ ] Document API endpoints
- [ ] Add architecture overview

#### T045: Code Review & Cleanup
- **Description:** Final code review and cleanup
- **Acceptance:** PR approved and merged
- [ ] Remove debug statements
- [ ] Ensure no TODO comments remain (or document them)
- [ ] Run linters (ruff, mypy) and formatters (black)
- [ ] Run frontend linters (eslint, tsc)
- [ ] Create pull request
- [ ] Update spec status to [DONE]

---

## Task Summary

| Status | Count |
|--------|-------|
| Total Tasks | 45 |
| Completed | 45 |
| In Progress | 0 |
| Not Started | 0 |

---

## Execution Wave DAG

```mermaid
flowchart TB
    subgraph Wave1 ["Wave 1: Setup"]
        T001[T001: Project Structure]
    end
    
    subgraph Wave2 ["Wave 2: Foundation"]
        T002[T002: Database]
        T003[T003: Schemas]
        T004[T004: OpenTelemetry]
        T032[T032: Frontend Setup]
    end
    
    subgraph Wave3 ["Wave 3: MCP Layer"]
        T005[T005: MCP Types]
        T006[T006: Stdio Client]
        T007[T007: SSE Client]
        T008[T008: Reconnection]
    end
    
    subgraph Wave4 ["Wave 4: MCP Pool"]
        T009[T009: Client Pool]
        T010[T010: Health API]
        T011[T011: Pool Tests]
    end
    
    subgraph Wave5 ["Wave 5: Graph Core"]
        T012[T012: GraphState]
        T013[T013: Intent Classifier]
        T021[T021: Report Templates]
    end
    
    subgraph Wave6 ["Wave 6: Agents"]
        T014[T014: Data Gathering]
        T015[T015: Analysis]
        T016[T016: Report Compiler]
        T017[T017: Clarification]
        T018[T018: Error Handler]
    end
    
    subgraph Wave7 ["Wave 7: Graph + PDF"]
        T019[T019: StateGraph]
        T020[T020: Agent Tests]
        T022[T022: Markdown Builder]
        T023[T023: PDF Generator]
    end
    
    subgraph Wave8 ["Wave 8: Backend APIs"]
        T024[T024: Report Archival]
        T025[T025: Reports API]
        T026[T026: Cleanup Job]
        T027[T027: PDF Tests]
        T028[T028: Chat API]
        T029[T029: Events SSE]
        T030[T030: Traces API]
        T031[T031: Main App]
    end
    
    subgraph Wave9 ["Wave 9: Frontend"]
        T033[T033: TS Types]
        T034[T034: API Client]
        T035[T035: ChatPanel]
        T036[T036: NodeTracker]
        T037[T037: ObsFeed]
        T038[T038: ReportArchive]
        T039[T039: HealthStatus]
        T040[T040: Dashboard]
    end
    
    subgraph Wave10 ["Wave 10: Testing & Polish"]
        T041[T041: Integration]
        T042[T042: E2E]
        T043[T043: Performance]
        T044[T044: Docs]
        T045[T045: Cleanup]
    end
    
    T001 --> T002
    T001 --> T003
    T001 --> T004
    T001 --> T032
    
    T003 --> T005
    T005 --> T006
    T005 --> T007
    T007 --> T008
    
    T006 --> T009
    T007 --> T009
    T008 --> T009
    T009 --> T010
    T009 --> T011
    
    T003 --> T012
    T012 --> T013
    T001 --> T021
    
    T012 --> T014
    T013 --> T014
    T009 --> T014
    T014 --> T015
    T015 --> T016
    T012 --> T017
    T012 --> T018
    
    T014 --> T019
    T015 --> T019
    T016 --> T019
    T017 --> T019
    T018 --> T019
    T019 --> T020
    
    T021 --> T022
    T022 --> T023
    T023 --> T024
    T002 --> T024
    T024 --> T025
    T024 --> T026
    T023 --> T027
    T024 --> T027
    
    T019 --> T028
    T024 --> T028
    T019 --> T029
    T004 --> T030
    
    T010 --> T031
    T025 --> T031
    T028 --> T031
    T029 --> T031
    T030 --> T031
    
    T032 --> T033
    T033 --> T034
    T034 --> T035
    T034 --> T036
    T034 --> T037
    T034 --> T038
    T034 --> T039
    
    T035 --> T040
    T036 --> T040
    T037 --> T040
    T038 --> T040
    T039 --> T040
    
    T031 --> T041
    T040 --> T041
    T041 --> T042
    T042 --> T043
    T031 --> T044
    T040 --> T044
    T043 --> T045
    T044 --> T045
```

---

## Parallel Execution Opportunities

For maximum efficiency, these task groups can run in parallel:

| Wave | Parallel Tasks | Prerequisites |
|------|----------------|---------------|
| 2 | T002, T003, T004, T032 | T001 |
| 3 | T006, T007 | T005 |
| 5 | T012, T013, T021 | Wave 4 |
| 6 | T017, T018 | T012 |
| 8 | T028, T029, T030 | Wave 7 |
| 9 | T035, T036, T037, T038, T039 | T034 |

---

## Notes

- Tasks marked `[P]` can be executed in parallel to optimize development time
- Each User Story checkpoint validates that the story works independently
- Always run tests after completing each user story section
- Backend and frontend (T032+) can progress in parallel after T001
- MCP servers (feature 003) must be running for integration tests

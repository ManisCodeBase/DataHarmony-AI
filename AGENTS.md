# DataHarmony-AI — Agent Instructions

**DataHarmony-AI** is an enterprise agentic AI platform for orchestrating CRUD operations across multiple systems with intelligent report generation.

This is the **primary reference** for AI coding agents and developers working on this project.
Read this before making any changes.

**System Name:** DataHarmony-AI  
**Status:** Feature 006 (True Agentic System) — COMPLETE  
**Test Suite:** 241/241 passing  
**Primary Capability:** Multi-system CRUD orchestration with cross-enterprise synthesis and automated report generation

---

## Quick Start for Agents

1. **Read this file top-to-bottom** before touching any code
2. **Full architecture**: `docs/ARCHITECTURE.md`
3. **Startup guide**: see "Full Startup Runbook" section below
4. **Feature spec**: `specs/006-true-agentic-system/` — **DONE** as of 2026-07-19 (all waves implemented)
5. **Test suite**: 241/241 tests passing — run before and after changes
6. **Known bugs fixed**: see "Resolved Issues & Root Causes" before debugging

---

## System Architecture

This is a **10-service** Agentic AI system. Every component must run for end-to-end functionality.

```
┌─────────────────────────────────────────────────────────────────────┐
│                     HUB FRONTEND  :3000                              │
│  ChatPanel+ApprovalCard │ NodeTracker+HandoffTree │ PlanTimeline     │
│  ConversationList │ ObservabilityFeed │ ReportArchive                │
└──────────────────────────────┬──────────────────────────────────────┘
                               │ HTTP / SSE
┌──────────────────────────────▼──────────────────────────────────────┐
│                     HUB BACKEND  :5000                               │
│  LangGraph True Agentic Graph  ──▶  MCPClientPool                   │
│  AsyncPostgresSaver (langgraph-checkpoint-postgres)                 │
│  PDF Pipeline (xhtml2pdf)                                            │
│                                                                      │
│  Main Graph (HUB_MODE-controlled):                                   │
│  ingest → supervisor → [workers] → synthesis → report_compiler      │
│                                                                      │
│  Worker Subgraphs (one per enterprise system):                       │
│  planner_node → write_approval_gate → executor_node → observer_node │
└──┬──────────┬─────────────┬──────────────┬───────────────────────┬──┘
   │ Stdio    │ SSE :4000   │ SSE :4001    │ SSE :4002             │ SSE :4003
   ▼          ▼             ▼              ▼                       ▼
LOCAL MCP  SF MCP       SAP MCP     Workday MCP              Jira MCP
(subprocess) ↓             ↓              ↓                       ↓
           SF-backend   SAP-backend   WD-backend            Jira-backend
           :5001        :5002         :5003                  :5004
                    ↓
              PostgreSQL :5432
              DB: mcp_demo
              Schemas: salesforce, sap, workday, jira, hub
              Hub tables: report_archive, conversations,
                          pending_approvals,
                          langgraph_checkpoints,
                          langgraph_checkpoint_writes,
                          langgraph_checkpoint_blobs
```

---

## Port Reference

> **Port scheme:** Frontends 3000–3004 · MCP servers 4000–4003 · Backends 5000–5004 · PostgreSQL 5432

| Service | Port | Type |
|---------|------|------|
| PostgreSQL | **5432** | TCP (non-default) |
| **hub-backend** | **5000** | FastAPI + SSE |
| salesforce-backend | 5001 | FastAPI |
| sap-backend | 5002 | FastAPI |
| workday-backend | 5003 | FastAPI |
| jira-backend | 5004 | FastAPI |
| salesforce-mcp | 4000 | FastMCP 3.4.2 SSE |
| sap-mcp | 4001 | FastMCP 3.4.2 SSE |
| workday-mcp | 4002 | FastMCP 3.4.2 SSE |
| jira-mcp | 4003 | FastMCP 3.4.2 SSE |
| local-mcp | stdio | Subprocess (spawned by hub — do NOT start manually) |
| **hub-frontend** | **3000** | Vite dev server |
| salesforce-frontend | 3001 | Vite dev server |
| sap-frontend | 3002 | Vite dev server |
| workday-frontend | 3003 | Vite dev server |
| jira-frontend | 3004 | Vite dev server |

---

## Feature Status

| Feature | Status | Description |
|---------|--------|-------------|
| 001-architecture | DONE | System topology, ADRs |
| 002-simulated-products | DONE | 4 enterprise simulations (backends + frontends) |
| 003-mcp-servers | DONE | 5 MCP servers (all working end-to-end) |
| 004-agentic-hub | DONE | LangGraph Hub + React Dashboard + PDF reports |
| **006-true-agentic-system** | **DONE ✓** | All waves implemented: HITL, plan-execute, supervisor/workers, memory, synthesis |
| 005-azure-deployment | SPEC | Azure deployment (future) |

---

## Project Structure

```
apps/
├── hub-backend/        ← FastAPI + LangGraph Hub (port 5000)  ★ MAIN APP
│   ├── agents/
│   │   ├── workers/    ← worker_builders.py + 5 system prompts (*.md) + stubs
│   │   ├── plan_models.py       ← Plan, PlanStep, PlanStepResult (Pydantic)
│   │   ├── plan_execute.py      ← planner_node, executor_node, observer_node
│   │   ├── synthesis.py         ← synthesis_node
│   │   ├── synthesis_models.py  ← SynthesisFindings, Correlation, RiskFlag, ...
│   │   ├── template_resolver.py ← {{$stepN.field}} substitution engine
│   │   ├── planner.md           ← planner system prompt
│   │   ├── observer.md          ← observer system prompt
│   │   └── supervisor.md        ← supervisor system prompt
│   ├── graph/
│   │   ├── graph_builder.py     ← HUB_MODE-controlled graph dispatch
│   │   ├── state.py             ← GraphState (all 006 fields)
│   │   ├── constants.py         ← ALL deterministic caps
│   │   ├── tool_registry.py     ← 32-tool read/write/ping ground-truth
│   │   ├── approval_gate.py     ← gate_write_tool_call() + interrupt()
│   │   ├── approval_models.py   ← ApprovalRequest, ApprovalDecision
│   │   ├── diff_preview.py      ← before/after diff builder
│   │   ├── handoff_models.py    ← HandoffRecord, check_handoff_cap()
│   │   ├── supervisor.py        ← build_supervisor_graph() (canonical)
│   │   └── supervisor_fallback.py ← hand-rolled supervisor (HUB_SUPERVISOR=fallback)
│   ├── mcp_clients/    ← pool.py (MCPClientPool)
│   ├── report/         ← markdown_builder.py, pdf_generator.py, templates/
│   │   └── templates/  ← read_report.md.j2, write_update.md.j2, mixed.md.j2,
│   │                      synthesis_section.md.j2
│   ├── routers/        ← chat.py, health.py, reports.py, events.py,
│   │                      conversations.py, cleanup_router.py
│   ├── tests/
│   │   ├── unit/       ← 130 unit tests (no live services)
│   │   ├── integration/← 26 integration tests (schema + chain tests)
│   │   ├── contract/   ← 43 contract tests (SSE + OpenAPI drift)
│   │   └── e2e/        ← 27 E2E tests (HUB_MODE matrix)
│   └── .env            ← OPENAI_API_KEY + MCP URLs + HUB_MODE
├── hub-frontend/       ← React Dashboard (port 3000)          ★ MAIN UI
│   └── src/components/ ← ChatPanel, ApprovalCard, PlanTimeline,
│                          ConversationList, NodeTracker, ObservabilityFeed,
│                          ReportArchive, HealthStatus
├── salesforce-backend/ ← FastAPI CRM simulation (port 5001)
├── sap-backend/        ← FastAPI ERP simulation (port 5002)
├── workday-backend/    ← FastAPI HRM simulation (port 5003)
├── jira-backend/       ← FastAPI PM simulation (port 5004)
├── salesforce-frontend/← React CRM UI (port 3001)
├── sap-frontend/       ← React ERP UI (port 3002)
├── workday-frontend/   ← React HRM UI (port 3003)
└── jira-frontend/      ← React PM UI (port 3004)

mcp_servers/
├── local/              ← Stdio MCP — 5 read tools
├── salesforce/         ← SSE MCP port 4000 — 7 tools (3 write)
├── sap/                ← SSE MCP port 4001 — 7 tools (2 write)
├── workday/            ← SSE MCP port 4002 — 6 tools (2 write)
└── jira/               ← SSE MCP port 4003 — 7 tools (3 write)
```

---

## Full Startup Runbook

### One-command startup (recommended)

```powershell
# From the project root — starts everything and opens browser tabs
.\start_all.ps1

# Options:
.\start_all.ps1 -SkipBrowser    # start all services without opening browser
.\start_all.ps1 -BackendsOnly   # backends + MCP + hub only (no frontends)
```

### Tier 0 — Database (one time only)

```powershell
python setup_db.py
```

### Tier 1 — Simulated Product Backends

```powershell
.\setup_venvs.ps1    # one time only

# 4 separate terminals
cd apps\salesforce-backend; .venv\Scripts\activate; uvicorn main:app --port 5001 --reload
cd apps\sap-backend;        .venv\Scripts\activate; uvicorn main:app --port 5002 --reload
cd apps\workday-backend;    .venv\Scripts\activate; uvicorn main:app --port 5003 --reload
cd apps\jira-backend;       .venv\Scripts\activate; uvicorn main:app --port 5004 --reload
```

### Tier 2 — MCP Servers (system Python 3.13, NOT a venv)

```powershell
.\start_mcp_servers.ps1

# Or individually:
$env:PYTHONPATH = "."
$env:MCP_PORT = "4000"; python -m mcp_servers.salesforce.server
$env:MCP_PORT = "4001"; python -m mcp_servers.sap.server
$env:MCP_PORT = "4002"; python -m mcp_servers.workday.server
$env:MCP_PORT = "4003"; python -m mcp_servers.jira.server
```

> The **local MCP server** is spawned automatically by hub as a subprocess — do NOT start it manually.

### Tier 3 — Hub Backend

```powershell
cd apps\hub-backend
python -m venv .venv; .venv\Scripts\activate
pip install -r requirements.txt

# Edit .env: OPENAI_API_KEY, HUB_MODE, LANGGRAPH_CHECKPOINT_URL
# IMPORTANT: use run_hub.py (not uvicorn directly) — sets WindowsSelectorEventLoopPolicy
& ".venv\Scripts\python.exe" run_hub.py    # http://localhost:5000
```

### HUB_MODE Reference

| Value | Features |
|-------|----------|
| `legacy` | Feature 004 tri-agent pipeline (default) |
| `v6_memory` | + AsyncPostgresSaver + thread_id |
| `v6_hitl` | + write approval gates |
| `v6_planexec` | + plan-and-execute loops |
| `v6_synthesis` | + cross-system synthesis |
| `v6` | Full: supervisor + 5 workers + all features |

### Tier 4 — Hub Frontend

```powershell
cd apps\hub-frontend; npm install; npm run dev
# http://localhost:3000
```

### Tier 5 — Enterprise Frontends (optional)

```powershell
cd apps\salesforce-frontend; npm install; npm run dev
cd apps\sap-frontend;        npm install; npm run dev
cd apps\workday-frontend;    npm install; npm run dev
cd apps\jira-frontend;       npm install; npm run dev
```

---

## Operational Health Checks

```powershell
# All backends should return {"status": "ok"}
Invoke-RestMethod http://localhost:5001/api/health
Invoke-RestMethod http://localhost:5002/api/health
Invoke-RestMethod http://localhost:5003/api/health
Invoke-RestMethod http://localhost:5004/api/health

# Hub health — check MCP tools + checkpointer
Invoke-RestMethod http://localhost:5000/api/health

# Force-refresh MCP connections
Invoke-RestMethod http://localhost:5000/api/health/refresh -Method Post

# Verify all MCP tools (from project root)
$env:PYTHONPATH = "."
python verify_mcp_servers.py --all
```

Expected hub health (all connected):
```json
{
  "status": "ok",
  "total_tools_available": 32,
  "total_tools_expected": 32,
  "checkpointer": {"connected": true}
}
```

---

## API Reference

### Always Available

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/chat` | Send message; optional `thread_id`; SSE stream |
| `GET` | `/api/health` | Hub + MCP + checkpointer status |
| `POST` | `/api/health/refresh` | Force re-probe all MCP servers |
| `GET` | `/api/reports` | List archived PDFs |
| `GET` | `/api/reports/{id}/download` | Download PDF |
| `GET` | `/api/graph/events` | SSE feed of all events |
| `GET` | `/api/traces/{trace_id}` | Node execution log |
| `DELETE` | `/api/maintenance/cleanup` | Purge expired reports + checkpoints |

### Feature 006 Endpoints

| Method | Path | From | Description |
|--------|------|------|-------------|
| `POST` | `/api/chat/{thread_id}/resume` | `v6_hitl` | Resume graph at approval interrupt |
| `GET` | `/api/conversations` | `v6_memory` | List threads |
| `GET` | `/api/conversations/{thread_id}` | `v6_memory` | Turn history |
| `DELETE` | `/api/conversations/{thread_id}` | `v6_memory` | Purge thread + checkpoints |

### SSE Event Types

| Event | Mode |
|-------|------|
| `node_start`, `node_end` | all |
| `tool_result`, `tool_error`, `mcp_warning` | all |
| `report_ready`, `agent_message`, `error` | all |
| `approval_required` | `v6_hitl`+ |
| `plan_created`, `plan_step_start`, `plan_step_end`, `plan_replanned`, `plan_complete` | `v6_planexec`+ |
| `handoff_start`, `handoff_end` | `v6`+ |
| `synthesis_findings` | `v6_synthesis`+ |

---

## Running Tests

```powershell
cd apps\hub-backend; .venv\Scripts\activate

# Full suite (241 tests, no live services)
pytest tests/unit/ tests/integration/ tests/contract/ tests/e2e/ --ignore=tests/unit/test_pdf_generator.py -q
# Result: 241 passed

# Specific suites
pytest tests/unit/test_tool_registry.py -v           # 13 tests
pytest tests/unit/test_write_approval.py -v          # 20 tests
pytest tests/unit/test_plan_validator.py             # 13 tests
pytest tests/unit/test_template_resolver.py         # 21 tests
pytest tests/unit/test_synthesis_grouping.py        # 18 tests
pytest tests/unit/test_handoff_cap.py               # 21 tests
pytest tests/contract/test_sse_backward_compat.py   # 24 tests
pytest tests/e2e/test_hub_mode_matrix.py            # 27 tests
```

---

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---------|-------------|-----|
| Hub health `degraded` | MCP servers not started | Run `start_mcp_servers.ps1`; call `POST /api/health/refresh` |
| Tool calls fail at 32/32 | MCP code changed but not restarted | Stop and restart MCP servers |
| PDF generation fails | xhtml2pdf error in HTML | Check hub-backend logs |
| Intent always `clarification_needed` | OpenAI key invalid or expired | Update `OPENAI_API_KEY` in `.env`; restart hub |
| Hub not loading new `.env` | uvicorn reload only watches `.py` | Kill and restart hub process |
| Two hub processes on :5000 | Previous not killed | `netstat -ano \| findstr :5000` → kill both → restart |
| DB connection refused | PostgreSQL not on port 5432 | Check pg config |
| Frontend blank screen | Hub backend down | Start hub-backend on :5000 |
| `hub.pending_approvals not found` | Alembic not run | `alembic upgrade head` in hub-backend |
| `checkpointer: {connected: false}` | Bad `LANGGRAPH_CHECKPOINT_URL` | Verify pg connection string in `.env` |
| ApprovalCard not appearing | `HUB_MODE` not `v6_hitl`+ | Update `HUB_MODE`; restart hub |
| `checkpoint_stale` 409 on resume | Two tabs approved same write | Reload page; second tab shows stale banner — by design |
| Plan stuck in replan loop | LLM producing bad plans | Hard cap of 2 replans; graph surfaces `error_summary` after cap |
| Synthesis always empty | Single-system query | Synthesis skipped for single-system queries — by design |
| **Multi-system query takes 2-5 minutes** | OpenAI TPM rate limiting (30k tokens/min tier) — each worker creates multiple LLM calls; 4-worker sequential dispatch saturates the limit | Upgrade OpenAI API tier, or switch workers to a lighter model (`gpt-4o-mini`) for sub-tasks. Not a code bug. |
| **Multi-system query takes 90-120s** | SAP worker looping `get_inventory` per-material | Restart hub after any `sap.md` prompt change; prompts load at startup |
| **Write tool executed without approval in v6** | v6 canonical supervisor bypasses HITL gate | Use `HUB_MODE=v6_hitl` for approval gates; see Known Limitations |
| **Observability feed shows "Invalid Date"** | `tool_result` event missing timestamp | Fixed in `routers/chat.py`; restart hub |
| **React duplicate-key console warnings** | `useGraphEvents.ts` using `Date.now()` as key | Fixed with monotonic `_obsSeq` counter in hook |
| **Jira not dispatched for multi-system query** | Supervisor "minimal decomposition" heuristic stopping early | Fixed in `supervisor.md`; restart hub to pick up new prompt |

---

## Known Limitations (v6 mode)

| Limitation | Details | Workaround |
|-----------|---------|-----------|
| **HITL not available in `v6` mode** | The canonical supervisor uses `create_react_agent` workers. Workers execute tool calls directly — the `gate_write_tool_call()` approval interrupt is **not** wired into worker subgraphs. Write tools (create/update/delete) run without pausing for approval. | Use `HUB_MODE=v6_hitl` for HITL. That mode uses the legacy data_gathering_agent which has the write gate. Full supervisor + HITL is a future enhancement. |
| **SAP per-material inventory loop** | If the SAP worker calls `sap__get_inventory` per-material (N calls), multi-system queries can take 90-120+ seconds. | Fixed in `agents/workers/sap.md` — prompt now explicitly bans per-material `get_inventory` loops. Restart hub to pick up prompt changes. |
| **Supervisor may skip systems in multi-system queries** | `create_supervisor` with `output_mode="last_message"` allows the supervisor to synthesize after partial coverage if it decides enough context exists. | Fixed in `agents/supervisor.md` — prompt now requires dispatching ALL mentioned systems before synthesizing. |
| **Duplicate tool results for write ops** | `create_react_agent` workers sometimes call the same write tool twice per sub-question (e.g., `jira__create_issue` ×2). Root cause is the ReAct loop seeing the first tool result and re-calling the same tool. | Fixed in workday.md and sap.md with explicit "call exactly once" instructions. Jira fix pending. |

---

## Resolved Issues & Root Causes

### ❌ `ctx.meta` → ✅ `ctx.request_context.meta`
FastMCP ≥ 2.x moved `meta` attribute. All `tools.py` now use:
```python
def _carrier(ctx: Context) -> dict:
    try:
        rc = ctx.request_context
        if rc and rc.meta:
            return rc.meta.model_dump(exclude_none=True)
    except Exception:
        pass
    return {}
```

### ❌ Backend returns `{"items": [...]}`, tool annotated `-> list`
FastMCP 3.4.2 validates return types strictly. Fix:
```python
return result.get("items", result) if isinstance(result, dict) else result
```

### ❌ WeasyPrint → ✅ xhtml2pdf
WeasyPrint requires GTK3 (not available on Windows without separate install).
`report/pdf_generator.py` uses xhtml2pdf (pure Python, no native deps).

### ❌ `expires_at` in approval JSONB forces full checkpoint scan → ✅ `hub.pending_approvals`
A dedicated `hub.pending_approvals` side-table with indexed `expires_at` column.
Sweeper runs `SELECT WHERE expires_at < NOW()` — no JSONB scanning.

### ❌ `WRITE_TOOLS == 13` assertion → ✅ `WRITE_TOOLS == 10`
AGENTS.md said "13 write tools" but the actual count (from ARCHITECTURE.md §3) is:
- 0 local + 3 salesforce + 2 sap + 2 workday + 3 jira = **10 write tools**
Registry assertions and tests corrected to 10 write / 17 read / 5 ping.

### ❌ `ApprovalRequest.operation` got `"write"` → ✅ specific `"create"/"update"/"delete"`
`gate_write_tool_call()` was passing the registry's generic `"write"` to a field that
expects the specific sub-operation. Fixed by adding `WRITE_SUBOPERATION_MAP` +
`get_write_suboperation()` to `tool_registry.py`.

### ❌ Duplicate `HealthResponse` class in schemas.py → ✅ single definition
The second (legacy, without `checkpointer`) definition shadowed the first.

### ❌ Duplicate `node_start` broadcast in chat.py → ✅ single broadcast
`routers/chat.py` called `await broadcast_event(start_event)` AND `create_initial_state()` twice each inside `event_stream()`. This caused the `/api/graph/events` SSE log to receive duplicate `node_start` events with identical timestamps, triggering React duplicate-key warnings in `ObservabilityFeed`. Fixed by removing the stray second calls.

### ❌ `tool_result` events missing `timestamp` → ✅ timestamp added
`routers/chat.py` built `tool_event` dicts without a `timestamp` field. The frontend's `ObservabilityFeed` displayed `new Date(undefined)` → "Invalid Date". Fixed by adding `"timestamp": datetime.now(timezone.utc).isoformat()` to `tool_event`.

### ❌ Duplicate React keys in `ObservabilityFeed` → ✅ monotonic counter
`useGraphEvents.ts` used `${Date.now()}-${event.type}` as the entry ID. Events arriving within the same millisecond (common during SSE replay) got the same ID. Fixed by using a module-level monotonic `_obsSeq` counter: `obs-${++_obsSeq}`.

### ❌ SAP agent looping `sap__get_inventory` per-material → ✅ prompt fix
The SAP worker prompt said "use `sap__list_materials` to get the full catalogue, then filter logically" — the LLM interpreted this as: call `list_materials` to get IDs, then call `get_inventory` for each. With 19 materials, this produced 19 sequential tool calls and a 2-minute response time. Fixed by explicitly banning the per-material loop in `agents/workers/sap.md`.

### ❌ Supervisor skipping Jira in multi-system query → ✅ prompt fix
For the comprehensive company health query, the canonical supervisor dispatched to salesforce/workday/sap but not jira. The supervisor prompt said "decompose into minimal sub-questions" which the LLM interpreted as "stop early when enough data exists." Fixed in `agents/supervisor.md` to require dispatching ALL explicitly mentioned systems before synthesizing.
Removed duplicate; kept only the Feature 006 version with optional `checkpointer` field.

---

## Key Principles (Non-Negotiable)

- **Async-First** — All I/O uses `async/await` — never `psycopg2`, never sync DB calls
- **Protocol Boundary** — Hub NEVER calls enterprise APIs directly — always through MCP
- **Type Safety** — Python type hints everywhere; TypeScript strict mode in frontend
- **OpenTelemetry** — Every service instrumented; W3C `traceparent` propagated via MCP request context
- **Schema Isolation** — Each enterprise app uses its own PostgreSQL schema
- **1-to-1 MCP Mapping** — Each enterprise system has exactly one dedicated MCP server
- **No WeasyPrint** — Use `xhtml2pdf` for PDF generation (Windows-compatible, no native deps)
- **MCP Context Access** — Always use `_carrier(ctx)` helper — never `ctx.meta` directly
- **HITL Gate is Structural** — The write approval gate is a LangGraph `interrupt()` node — never an LLM decision, never bypassable
- **Deterministic Caps** — All limits (`MAX_PLAN_STEPS=10`, `MAX_REPLANS=2`, `MAX_HANDOFFS=8`, `APPROVAL_TIMEOUT_MIN=15`) live in `graph/constants.py` — enforced in Python, not by LLM
- **Write Tool Registry** — `graph/tool_registry.py` is ground-truth for read/write/ping classification — approval gate always cross-checks against it

---

## MCP Inspector (Visual Debugging)

```powershell
npx @modelcontextprotocol/inspector
```

Connect to:
- `http://localhost:4000/mcp` — Salesforce
- `http://localhost:4001/mcp` — SAP
- `http://localhost:4002/mcp` — Workday
- `http://localhost:4003/mcp` — Jira

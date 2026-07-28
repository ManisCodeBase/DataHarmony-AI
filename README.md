# DataHarmony-AI — Enterprise CRUD Orchestration with Agentic Intelligence

A production-grade enterprise agentic AI platform that orchestrates full CRUD operations across 4 simulated enterprise systems (Salesforce CRM, SAP ERP, Workday HRM, Jira PM). Built with LangGraph multi-agent supervisor/workers, persistent memory, HITL write approvals, plan-and-execute reasoning, cross-system synthesis, and intelligent PDF report generation — all streaming to a unified React dashboard in real time.

> **Status:** Feature 006 (True Agentic System) — **COMPLETE**. All 6 waves implemented. **241/241 tests passing.**
> **Frontend:** Fully reorganized tabbed RightPanel (Activity / Events / Reports) with real-time badge counts, auto-switching, and Wave 3-5 event support.

---

## What The System Demonstrates

| Feature | HUB_MODE | What You See |
|---------|----------|--------------|
| Multi-system PDF reports | `legacy`+ | Any data question → professional A4 PDF |
| Multi-turn persistent memory | `v6_memory`+ | Follow-up questions work; browser reload restores chat |
| HITL write approvals | `v6_hitl` only | ApprovalCard with diff preview; graph pauses until you decide |
| Plan-and-execute chaining | `v6_planexec`+ | PlanTimeline; Step 2 args resolved from Step 1 output |
| Cross-system synthesis | `v6_synthesis`+ | PDF "Cross-System Insights" with correlations and risk flags |
| Supervisor + 5 workers | `v6` | NodeTracker handoff tree; 5 specialist agents (HITL not active — see note) |

> ⚠️ **HITL note:** In `HUB_MODE=v6`, write tools execute directly inside `create_react_agent` worker subgraphs — the approval interrupt is **not** triggered. Set `HUB_MODE=v6_hitl` to use the legacy pipeline with the write gate.

---

## System Architecture

```
┌────────────────────────────────────────────────────────────────────────────┐
│                    HUB FRONTEND  :3000                                      │
│  ChatPanel  ●  ApprovalCard  ●  PlanTimeline  ●  ConversationList          │
│  NodeTracker (handoff tree)  ●  ObservabilityFeed  ●  ReportArchive        │
│  RightPanel: Activity | Events | Reports tabs with live badge counts       │
└─────────────────────────────┬──────────────────────────────────────────────┘
                              │ POST /api/chat  (SSE streaming)
                              │ POST /api/chat/{id}/resume  (HITL)
┌─────────────────────────────▼──────────────────────────────────────────────┐
│  HUB BACKEND  :5000  (FastAPI + LangGraph 0.6)                             │
│                                                                             │
│  LangGraph Graph (HUB_MODE-controlled):                                    │
│    legacy:       ingest → data_gathering → analysis → report_compiler      │
│    v6_planexec:  ingest → [planner→executor→observer] → analysis → compiler│
│    v6_synthesis: ... → synthesis_node → report_compiler                    │
│    v6:           ingest → supervisor → [5 workers] → synthesis → compiler  │
│                                                                             │
│  AsyncPostgresSaver  ●  HITL interrupt() (v6_hitl only)  ●  xhtml2pdf      │
└──┬──────────┬─────────────┬──────────────┬───────────────────────────────┘
   │ stdio    │ SSE :4000   │ SSE :4001    │ SSE :4002     │ SSE :4003
   ▼          ▼             ▼              ▼               ▼
LOCAL MCP  SF MCP       SAP MCP     Workday MCP        Jira MCP
subprocess  SF-backend  SAP-backend  WD-backend         Jira-backend
            :5001       :5002        :5003              :5004
                              ↓
                     PostgreSQL :5433 (mcp_demo)
                     hub.conversations  hub.pending_approvals
                     hub.langgraph_checkpoints  hub.report_archive

Enterprise UIs (live-polling 3s refresh):
  salesforce-frontend :3001  ●  sap-frontend     :3002
  workday-frontend    :3003  ●  jira-frontend     :3004
```

---

## Complete Port Reference

> **Port scheme:** Frontends 3000–3004 · MCP servers 4000–4003 · Backends 5000–5004 · PostgreSQL 5433

| Service | URL | Description |
|---------|-----|-------------|
| **Hub Dashboard** | http://localhost:3000 | Main AI hub UI — chat, approvals, plan timeline, reports |
| Salesforce CRM UI | http://localhost:3001 | Live CRM — accounts, opportunities, activities |
| SAP ERP UI | http://localhost:3002 | Live ERP — inventory, vendors, purchase orders |
| Workday HRM UI | http://localhost:3003 | Live HRM — employees, leave, payroll |
| Jira PM UI | http://localhost:3004 | Live PM — issues, sprints, comments |
| **Hub Backend API** | http://localhost:5000/docs | FastAPI Swagger — all 12 endpoints |
| Hub Health | http://localhost:5000/api/health | Real-time MCP + checkpointer status |
| Salesforce MCP | http://localhost:4000/mcp | FastMCP SSE — 7 tools |
| SAP MCP | http://localhost:4001/mcp | FastMCP SSE — 7 tools |
| Workday MCP | http://localhost:4002/mcp | FastMCP SSE — 6 tools |
| Jira MCP | http://localhost:4003/mcp | FastMCP SSE — 7 tools |

---

## Full Startup Guide

### One-command startup (after prerequisites)

```powershell
# Start everything — backends, MCP servers, hub, all frontends, open browser tabs
.\start_all.ps1

# Options:
.\start_all.ps1 -SkipBrowser    # no browser tabs
.\start_all.ps1 -BackendsOnly   # backends + MCP + hub only
```

Or follow the step-by-step guide below.

---

### Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| Python (system) | **3.13** | Used by MCP servers — NOT a venv |
| Python (hub venv) | **3.11+** | Hub backend uses its own `.venv` |
| Node.js | 18+ | All React frontends |
| PostgreSQL | **16** | Must run on **port 5433** (non-default!) |
| OpenAI API Key | — | GPT-4o access required |

---

### Step 1 — Database Setup (one time only)

```powershell
python setup_db.py
```

Expected: `✓ All schemas created (salesforce, sap, workday, jira, hub)`

---

### Step 2 — Python Virtual Environments (one time only)

```powershell
.\setup_venvs.ps1
```

---

### Step 3 — Configure the Hub

```powershell
cd apps\hub-backend
copy .env.example .env
```

Edit `.env`:

```env
OPENAI_API_KEY=sk-proj-...

# Staged rollout (start with legacy, promote to v6 for full demo)
HUB_MODE=legacy
LANGGRAPH_CHECKPOINT_URL=postgresql://Mani:Mani%40pg01@localhost:5433/mcp_demo

SALESFORCE_MCP_URL=http://localhost:4000/sse
SAP_MCP_URL=http://localhost:4001/sse
WORKDAY_MCP_URL=http://localhost:4002/sse
JIRA_MCP_URL=http://localhost:4003/sse
```

---

### Step 4 — Start All Services (in order)

**Tier 1 — Enterprise Backends (4 terminals)**

```powershell
# Terminal 1
cd apps\salesforce-backend; .venv\Scripts\activate
uvicorn main:app --port 5001 --reload

# Terminal 2
cd apps\sap-backend; .venv\Scripts\activate
uvicorn main:app --port 5002 --reload

# Terminal 3
cd apps\workday-backend; .venv\Scripts\activate
uvicorn main:app --port 5003 --reload

# Terminal 4
cd apps\jira-backend; .venv\Scripts\activate
uvicorn main:app --port 5004 --reload
```

**Tier 2 — MCP Servers (system Python 3.13, 1 terminal)**

```powershell
.\start_mcp_servers.ps1
```

> MCP servers do NOT auto-reload. Restart after editing `mcp_servers/*/tools.py`.

**Tier 3 — Hub Backend**

```powershell
cd apps\hub-backend; .venv\Scripts\activate
# IMPORTANT: use run_hub.py — sets WindowsSelectorEventLoopPolicy on Windows
& ".venv\Scripts\python.exe" run_hub.py
# http://localhost:5000
```

**Tier 4 — Hub Frontend**

```powershell
cd apps\hub-frontend
npm install    # first time only
npm run dev
# Opens http://localhost:3000
```

**Tier 5 — Enterprise Frontends (optional — recommended for write demos)**

```powershell
# Run each in its own terminal
cd apps\salesforce-frontend; npm install; npm run dev
cd apps\sap-frontend;        npm install; npm run dev
cd apps\workday-frontend;    npm install; npm run dev
cd apps\jira-frontend;       npm install; npm run dev
```

---

### Step 5 — Verify Everything Is Running

```powershell
Invoke-RestMethod http://localhost:5000/api/health
```

Expected (legacy mode):
```json
{
  "status": "ok",
  "mcp_servers": {
    "local":      {"connected": true, "tools": 5},
    "salesforce": {"connected": true, "tools": 7},
    "sap":        {"connected": true, "tools": 7},
    "workday":    {"connected": true, "tools": 6},
    "jira":       {"connected": true, "tools": 7}
  },
  "total_tools_available": 32,
  "total_tools_expected": 32
}
```

Expected (v6_memory+ adds): `"checkpointer": {"connected": true}`

If any server shows `connected: false`:
```powershell
Invoke-RestMethod http://localhost:5000/api/health/refresh -Method Post
```

---

## HUB_MODE — Staged Rollout

Change `HUB_MODE` in `.env` and restart hub-backend to unlock features:

| `HUB_MODE` | Unlocks | Key UI Change |
|---|---|---|
| `legacy` | Feature 004 baseline | Tri-agent pipeline, PDF reports |
| `v6_memory` | + Persistent conversations | ConversationList sidebar; browser reload restores chat |
| `v6_hitl` | + Write approval gates | ApprovalCard with diff preview and countdown timer |
| `v6_planexec` | + Plan-and-execute loop | PlanTimeline with live step pills and durations |
| `v6_synthesis` | + Cross-system synthesis | PDF "Cross-System Insights" section |
| `v6` | Full supervisor + workers | NodeTracker supervisor→worker handoff tree |

**Rollback is instant:** set `HUB_MODE=legacy` and restart. No migration needed.

---

## UI Guide — Hub Dashboard (http://localhost:3000)

| Component | Location | What It Shows |
|---|---|---|
| **ChatPanel** | Center | Message input + streaming AI response + event log |
| **ApprovalCard** | In ChatPanel | Write approval: diff preview, Approve/Reject/Modify, countdown (v6_hitl+) |
| **PlanTimeline** | Right panel | Live step status: pending → running → success/failed + durations (v6_planexec+) |
| **ConversationList** | Left sidebar | Thread history: switch, delete, new conversation (v6_memory+) |
| **NodeTracker** | Right sidebar | Graph node log + supervisor→worker handoff tree (v6+) |
| **ObservabilityFeed** | Bottom | Real-time SSE event stream — every event the backend emits |
| **ReportArchive** | Tab | All generated PDFs — click to download |
| **HealthStatus** | Header | Green/yellow/red dots per MCP server + 32/32 tool count |

### Enterprise Frontend UIs

Each enterprise app shows **live-polling data grids** (3-second auto-refresh).  
When the AI writes to a system, the data changes appear in real time:

| App | URL | Tabs |
|---|---|---|
| Salesforce CRM | http://localhost:3001 | Accounts · Opportunities · Activities |
| SAP ERP | http://localhost:3002 | Materials · Vendors · Purchase Orders · Cost Centers |
| Workday HRM | http://localhost:3003 | Employees · Leave Requests · Payroll |
| Jira PM | http://localhost:3004 | Issues · Sprints · Boards |

---

## Real-Time Test Scenarios

### Scenario 1: Simple Read Report (all modes)

**Prompt:**
> `Show me all Salesforce accounts with their industry and annual revenue`

**Watch:** ChatPanel streams `node_start → tool_result (salesforce__list_accounts) → report_ready`. PDF download link appears.

**Verify:** ReportArchive tab shows new PDF. Download it — check the data table and executive summary.

---

### Scenario 2: Multi-System Data Query (v6_planexec+ recommended)

**Prompt:**
> `List all Workday employees and show me SAP materials with low stock`

**Watch:** PlanTimeline renders two steps — Step 0 (workday__list_employees) then Step 1 (sap__list_materials). Each pill: pending → running → done with duration.

**Verify:** PDF contains both a Workday employees table and a SAP materials table.

---

### Scenario 3: Human-in-the-Loop Write Approval (v6_hitl)

**Prompt:**
> `Create a new Salesforce account for Acme Corp with annual revenue of $2,500,000`

**Watch:**
1. PlanTimeline shows Step 0: `salesforce__create_account`
2. **ApprovalCard appears** — human summary + "New record" diff preview + 15-min countdown
3. Click **Approve** → graph resumes → account created → PDF generated

**Also try:**
- **Modify**: Click Modify → Monaco JSON editor opens → change `annual_revenue` → Submit
- **Reject**: Click Reject → graph logs rejection → final message notes the write was skipped

**Verify in enterprise UI:** Open http://localhost:5174 → Accounts tab → new account appears instantly (live polling)

---

### Scenario 4: Multi-Turn Conversation Memory (v6_memory)

**Turn 1:**
> `Show me all SAP materials`

**Turn 2 (same thread — do NOT press New Conversation):**
> `Now filter that to only items with quantity less than 100`

**Watch:** ConversationList shows turn count incrementing. Turn 2 agent knows "that" refers to the SAP materials.

**Verify persistence:** Reload the browser page. ConversationList still shows the thread. Click it to restore the full history.

---

### Scenario 5: Cross-System Intelligence (v6_synthesis)

**Prompt:**
> `For each Salesforce opportunity over $500,000 in Q3, check if the assigned rep has an active Workday leave request and flag at-risk deals`

**Watch:** PlanTimeline shows 3+ steps where Step 2 args contain `{{$step0.result.items[0].owner_id}}` resolved from Step 0 output.

**Verify:** PDF "Cross-System Insights" section includes:
- **Correlations:** Salesforce opportunities linked to Workday employees by owner_id
- **Risk Flags:** N opportunities assigned to reps currently on leave  
- **Recommendations:** Reassign at-risk opportunities before quarter close

---

### Scenario 6: Full Supervisor + Worker Dispatch (v6)

**Prompt:**
> `Give me a full enterprise health check: Salesforce pipeline status, SAP inventory alerts, Workday headcount, and open critical Jira bugs`

**Watch:** NodeTracker shows the supervisor→worker handoff tree — 4 workers dispatched sequentially: `salesforce_agent → sap_agent → workday_agent → jira_agent`, each showing Running → Done.

**Verify:** PDF contains all 4 system sections + "Cross-System Insights".

---

### Scenario 7: Approval Timeout Demo (v6_hitl)

For a faster demo, temporarily set `APPROVAL_TIMEOUT_MIN=1` in `.env` and restart hub.

**Prompt:**
> `Update Workday employee E001 department to Engineering`

**Watch:**
1. ApprovalCard appears with 1-min countdown
2. Do NOT click anything — timer turns orange at <2 min remaining
3. After expiry: "Expired — waiting for auto-reject"
4. Background sweeper fires (within 60s) — graph auto-rejects
5. Final message: "Approval timed out and was automatically rejected"

---

### Scenario 8: Concurrent Tab Race Condition (v6_hitl)

1. Open http://localhost:5173 in **two browser tabs** simultaneously
2. Prompt: `Create a Jira issue titled Test-001 in project DEMO`
3. ApprovalCard appears in both tabs
4. Click **Approve** in Tab 1 → success
5. Click **Approve** in Tab 2 → **409 red banner:** "This approval was already decided in another tab."
6. Banner auto-dismisses in 5 seconds

---

## Testing & Validation

For complete step-by-step testing procedures including expected outputs, verification steps, and success criteria for all 5 production readiness scenarios, see:

→ **[specs/007-5-5-readiness/TESTING_GUIDE.md](specs/007-5-5-readiness/TESTING_GUIDE.md)**

Quick reference for operators:
→ [Pending_items/QUICK_REFERENCE.md](Pending_items/QUICK_REFERENCE.md)

---

## Running the Test Suite

```powershell
cd apps\hub-backend
.venv\Scripts\activate

# Full test run (241 tests, no live services needed)
pytest tests/unit/ tests/integration/ tests/contract/ tests/e2e/ --ignore=tests/unit/test_pdf_generator.py -q
# Result: 241 passed, 0 failed

# By wave
pytest tests/unit/test_tool_registry.py -v           # Wave 0-1: tool registry (13 tests)
pytest tests/unit/test_write_approval.py -v          # Wave 2: HITL approval (20 tests)
pytest tests/unit/test_plan_validator.py -v          # Wave 3: plan models (13 tests)
pytest tests/unit/test_template_resolver.py -v       # Wave 3: template resolver (21 tests)
pytest tests/integration/test_plan_execute_chain.py  # Wave 3: 3-step chain (5 tests)
pytest tests/unit/test_synthesis_grouping.py -v      # Wave 4: synthesis (18 tests)
pytest tests/unit/test_handoff_cap.py -v             # Wave 5: supervisor cap (21 tests)
pytest tests/contract/ tests/e2e/ -v                 # Wave 6: backward compat (70 tests)
```

---

## MCP Tool Registry (32 tools)

| System | Port | Read (17) | Write (10) | Ping (5) |
|---|---|---|---|---|
| **Local** | stdio | `get_employee` `get_cost_center` `get_org_chart` `list_internal_projects` | — | `ping` |
| **Salesforce** | 8010 | `list_accounts` `get_account` `list_opportunities` | `create_account` `update_opportunity` `log_activity` | `ping` |
| **SAP** | 8011 | `get_inventory` `list_materials` `list_vendors` `get_cost_center_spend` | `create_purchase_order` `update_inventory` | `ping` |
| **Workday** | 8012 | `get_employee` `list_employees` `get_payroll_summary` | `create_leave_request` `update_employee` | `ping` |
| **Jira** | 8013 | `list_issues` `get_issue` `list_sprints` | `create_issue` `update_issue_status` `add_comment` | `ping` |

> **All 10 write tools require human approval** when `HUB_MODE=v6_hitl`+.  
> `graph/tool_registry.py` classifies all 32 tools — LLM misclassification cannot bypass the gate.

---

## MCP Inspector (Visual Debugging)

```powershell
npx @modelcontextprotocol/inspector
```

Connect to any MCP server to browse tools, call them manually, and inspect payloads:
- Salesforce: `http://localhost:8010/mcp`
- SAP: `http://localhost:8011/mcp`
- Workday: `http://localhost:8012/mcp`
- Jira: `http://localhost:8013/mcp`

---

## API Reference

### Always Available

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/chat` | Send message; optional `thread_id`; returns SSE stream |
| `GET` | `/api/health` | MCP servers + checkpointer status |
| `POST` | `/api/health/refresh` | Force re-probe all MCP servers |
| `GET` | `/api/reports` | List archived PDFs |
| `GET` | `/api/reports/{id}/download` | Download a PDF |
| `GET` | `/api/graph/events` | SSE feed of all graph events |
| `GET` | `/api/traces/{trace_id}` | Node execution log |
| `DELETE` | `/api/maintenance/cleanup` | Purge expired reports + checkpoints |

### Feature 006 Endpoints

| Method | Endpoint | From | Description |
|---|---|---|---|
| `POST` | `/api/chat/{thread_id}/resume` | `v6_hitl` | Resume graph paused at interrupt |
| `GET` | `/api/conversations` | `v6_memory` | List threads |
| `GET` | `/api/conversations/{thread_id}` | `v6_memory` | Turn history |
| `DELETE` | `/api/conversations/{thread_id}` | `v6_memory` | Purge thread + checkpoints |

Full interactive docs: **http://localhost:8005/docs**

---

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Hub health `degraded` | MCP servers not started | Run `start_mcp_servers.ps1`; call `/api/health/refresh` |
| `32/32` but tool calls fail | Code changed — servers need restart | Restart MCP servers (no auto-reload) |
| PDF not generated | xhtml2pdf error | Check hub-backend logs |
| `401 Unauthorized` | Invalid OpenAI key | Update `OPENAI_API_KEY` in `.env`; restart hub |
| DB connection refused | PostgreSQL not on port 5433 | Check pg config — this project uses 5433 |
| Frontend blank screen | Hub backend not running | Start hub-backend on :8005 first |
| `checkpointer: false` | Wrong checkpoint URL | Check `LANGGRAPH_CHECKPOINT_URL` in `.env` |
| ApprovalCard missing | Wrong `HUB_MODE` | Set `HUB_MODE=v6_hitl` or higher |
| PlanTimeline missing | Wrong `HUB_MODE` | Set `HUB_MODE=v6_planexec` or higher |
| `409 checkpoint_stale` | Two tabs approved same write | Expected — reload the other tab |
| `hub.pending_approvals not found` | Alembic not run | `alembic upgrade head` in hub-backend |
| Intent always `clarification_needed` | LLM call failing | Check `OPENAI_API_KEY` |

---

## Key Design Principles

- **Async-First** — All I/O uses `async/await`; no blocking calls
- **Protocol Boundary** — Hub NEVER calls enterprise APIs directly; always through MCP
- **HITL Gate is Structural** — Write approvals are `interrupt()` nodes — never bypassed by LLM
- **Deterministic Caps** — All limits enforced in `graph/constants.py` (10 steps, 2 replans, 8 handoffs, 15-min timeout)
- **Write Tool Registry** — `graph/tool_registry.py` is ground-truth for all 32 tools; LLM misclassification cannot bypass approval
- **Graceful Degradation** — Continues in degraded mode when some MCP servers are unavailable
- **Staged Rollout** — Every `HUB_MODE` stage is independently runnable and instantly reversible

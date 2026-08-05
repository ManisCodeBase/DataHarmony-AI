# DataHarmony-AI — Enterprise CRUD Orchestration with Agentic Intelligence

A production-grade enterprise agentic AI platform that orchestrates full CRUD operations across 4 simulated enterprise systems (Salesforce CRM, SAP ERP, Workday HRM, Jira PM). Built with LangGraph multi-agent supervisor/workers, persistent memory, HITL write approvals, plan-and-execute reasoning, cross-system synthesis, and intelligent PDF report generation — all streaming to a unified React dashboard in real time.

> **Status:** Feature 006 (True Agentic System) — **COMPLETE**. All 6 waves implemented. **241/241 tests passing.**  
> **Frontend:** Fully reorganized tabbed RightPanel (Activity / Events / Reports) with real-time badge counts, auto-switching, and Wave 3-5 event support.  
> **Database:** PostgreSQL on non-standard port **5432**. MCP servers (SSE) run inside the hub-backend `.venv` via `start_all.ps1`.

---

## Architecture Diagram (Mermaid)

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {
  'primaryColor': '#111827',
  'primaryTextColor': '#f8fafc',
  'primaryBorderColor': '#334155',
  'lineColor': '#64748b',
  'secondaryColor': '#0f172a',
  'tertiaryColor': '#f8fafc'
}}}%%
flowchart LR
    User(["User / Operator<br/>Example prompts<br/>• Create account<br/>• Risk analysis<br/>• Show report"]) --> UI["React Dashboard<br/>Hub Frontend :3000"]

    UI --> Orchestrator["FastAPI + LangGraph<br/>Stage 1: Ingest & intent<br/>Stage 2: Plan / execute<br/>Stage 3: HITL approval"]
    Orchestrator --> MCP["FastMCP SSE Layer<br/>Salesforce / SAP / Workday / Jira<br/>+ Local MCP"]
    MCP --> Enterprise["Enterprise Simulators<br/>CRM / ERP / HR / PM<br/>:5001 - :5004"]

    Orchestrator --> DB[("PostgreSQL<br/>Conversations / checkpoints<br/>approvals / reports")]
    Orchestrator --> Report["Report Generator<br/>Markdown → PDF / HTML"]
    Report --> Archive["Report Archive<br/>Downloadable PDF"]
    Archive --> UI

    Orchestrator --> Events["Streaming Events<br/>Plan / tool results / synthesis / approvals"]
    Events --> UI

    subgraph Azure["Azure Cloud Platform (Reference Architecture)"]
        AUI["Azure Static Web Apps<br/>React frontend"]
        AAPI["Azure Container Apps / App Service<br/>Hub backend"]
        AMCP["Azure Container Apps<br/>FastMCP services"]
        ADB[("Azure Database for PostgreSQL")]
        AAI["Azure OpenAI / AI Foundry<br/>LLM orchestration"]
        AOBS["Azure Monitor / App Insights"]
    end

    UI -.-> AUI
    Orchestrator -.-> AAPI
    MCP -.-> AMCP
    DB -.-> ADB
    Orchestrator -.-> AAI
    Orchestrator -.-> AOBS

    subgraph LocalDev["Local / Development Stack"]
        UI
        Orchestrator
        MCP
        Enterprise
        DB
        Report
        Archive
        Events
        User
    end

    classDef user fill:#111827,stroke:#0f172a,color:#f8fafc,stroke-width:2px;
    classDef ui fill:#2563eb,stroke:#1d4ed8,color:#ffffff,stroke-width:2px;
    classDef orchestrator fill:#0f766e,stroke:#115e59,color:#ffffff,stroke-width:2px;
    classDef mcp fill:#ea580c,stroke:#c2410c,color:#ffffff,stroke-width:2px;
    classDef enterprise fill:#7c3aed,stroke:#5b21b6,color:#ffffff,stroke-width:2px;
    classDef data fill:#16a34a,stroke:#166534,color:#ffffff,stroke-width:2px;
    classDef report fill:#f59e0b,stroke:#b45309,color:#ffffff,stroke-width:2px;
    classDef azure fill:#0ea5e9,stroke:#0369a1,color:#ffffff,stroke-width:2px;

    class User user;
    class UI ui;
    class Orchestrator orchestrator;
    class MCP mcp;
    class Enterprise enterprise;
    class DB,Archive data;
    class Report report;
    class AUI,AAPI,AMCP,ADB,AAI,AOBS azure;
```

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
                     PostgreSQL :5432 (mcp_demo)
                     hub.conversations  hub.pending_approvals
                     hub.langgraph_checkpoints  hub.report_archive

Enterprise UIs (live-polling 3s refresh):
  salesforce-frontend :3001  ●  sap-frontend     :3002
  workday-frontend    :3003  ●  jira-frontend     :3004
```

---

## Complete Port Reference

> **Port scheme:** Frontends 3000–3004 · MCP servers 4000–4003 · Backends 5000–5004 · PostgreSQL **5432** (standard port)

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
| Python | **3.13** | All venvs (hub-backend + 4 enterprise backends) |
| Node.js | **18+** | All React frontends |
| PostgreSQL | **17 or 18** | Standard port **5432** |
| OpenAI API Key | — | GPT-4o access required |

> **MCP servers** run inside the hub-backend `.venv` (which has `fastmcp` installed). `start_all.ps1` handles this automatically — do **not** use system Python for MCP servers.

---

### Step 1 — Database Setup (one time only)

Create the `mcp_demo` database first (via psql, pgAdmin, or `createdb`), then run:

```powershell
# Creates schemas: salesforce, sap, workday, jira
python setup_db.py

# Creates hub tables: conversations, pending_approvals
cd apps\hub-backend
.venv\Scripts\python.exe run_migrations.py
```

---

### Step 2 — Python Virtual Environments (one time only)

Create the hub-backend venv first (MCP servers also use it):

```powershell
cd apps\hub-backend
python -m venv .venv
.venv\Scripts\pip.exe install -r requirements.txt
```

Then create venvs for the 4 enterprise backends (update `$root` to your actual path):

```powershell
$root = "D:\path\to\DataHarmony-AI\apps"
foreach ($b in @("salesforce-backend","sap-backend","workday-backend","jira-backend")) {
    python -m venv "$root\$b\.venv"
    & "$root\$b\.venv\Scripts\pip.exe" install -r "$root\$b\requirements.txt" -q
}
```

> **Note:** `setup_venvs.ps1` has a hardcoded path from an older environment — use the commands above instead.

---

### Step 3 — Configure the Hub

```powershell
cd apps\hub-backend
copy .env.example .env
```

Edit `.env`:

```env
OPENAI_API_KEY=sk-proj-...

# Database — standard port 5432, URL-encode special chars in password (@ → %40)
DATABASE_URL=postgresql+asyncpg://USER:PASS@localhost:5432/mcp_demo

# Staged rollout (start with legacy, promote to v6 for full demo)
HUB_MODE=legacy
LANGGRAPH_CHECKPOINT_URL=postgresql://USER:PASS@localhost:5432/mcp_demo

SALESFORCE_MCP_URL=http://localhost:4000/sse
SAP_MCP_URL=http://localhost:4001/sse
WORKDAY_MCP_URL=http://localhost:4002/sse
JIRA_MCP_URL=http://localhost:4003/sse

# Local MCP — MUST point to hub-backend venv Python, not system Python
LOCAL_MCP_COMMAND=D:\path\to\DataHarmony-AI\apps\hub-backend\.venv\Scripts\python.exe
LOCAL_MCP_ARGS=-m mcp_servers.local.server
```

> **Important:** `LOCAL_MCP_COMMAND` must be the absolute path to the hub venv Python. Using system Python causes `ModuleNotFoundError: No module named 'fastmcp'` at startup, leaving the local MCP disconnected (27/32 tools instead of 32/32).

Create matching `.env` files for the enterprise backends:

```powershell
# One line per backend, same DATABASE_URL
foreach ($b in @("salesforce-backend","sap-backend","workday-backend","jira-backend")) {
    "DATABASE_URL=postgresql+asyncpg://USER:PASS@localhost:5432/mcp_demo" | Set-Content "apps\$b\.env"
}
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

**Tier 2 — MCP Servers (1 terminal)**

```powershell
.\start_mcp_servers.ps1
```

> `start_mcp_servers.ps1` uses **system Python** — ensure `fastmcp` is installed there (`pip install fastmcp`). `start_all.ps1` uses the hub-backend `.venv` Python automatically (recommended).  
> MCP servers do NOT auto-reload — restart after editing `mcp_servers/*/tools.py`.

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

### Scenario 2: Multi-System Data Query (v6_planexec+ for Timeline; all modes supported)

**Prompt:**
> `List all Workday employees by department with their job titles. Also list all SAP materials with their categories and standard prices. Provide both in a single report.`

**Watch (v6_planexec+):** PlanTimeline renders two steps — Step 0 (`workday__list_employees`) then Step 1 (`sap__list_materials`). Each pill transitions pending → running → done with elapsed duration.

**Watch (v6_hitl/legacy):** Events tab shows two `tool_result` events — one for `workday` and one for `sap` — before `report_ready`.

**Verify:** PDF contains a Workday employees table (with department and job title) and an SAP materials table (with category and price). File size should be 12–15 KB.

---

### Scenario 3: Human-in-the-Loop Write Approval (v6_hitl)

**Prompt:**
> `Create a new Salesforce account for Innovate Labs with annual revenue of $3,500,000`

> ⚠️ `HUB_MODE=v6_hitl` uses the **legacy data_gathering graph** — there is no PlanTimeline for write requests. The ApprovalCard appears directly in the ChatPanel after the LLM calls the write tool.

**Watch:**
1. After sending the prompt, the hub classifies intent as `write_update`
2. The LLM calls `salesforce__create_account` — the HITL gate intercepts it
3. **ApprovalCard appears in ChatPanel** — human summary + diff preview + 15-min countdown
4. Click **Approve** → `POST /api/chat/{thread_id}/resume` → graph resumes → account created

**Also try:**
- **Modify**: Click Modify → Monaco JSON editor opens → change `annual_revenue` to `5000000` → Submit → new ApprovalCard shows updated value → Approve
- **Reject**: Click Reject → graph skips the tool call → response confirms the write was not executed

**Verify in enterprise UI:** Open http://localhost:3001 → Accounts tab → `Innovate Labs` appears within 3 seconds (live polling at 3s interval)

---

### Scenario 4: Multi-Turn Conversation Memory (v6_memory+)

**Turn 1:**
> `List all Jira issues that are currently in todo or in_progress status. Show each issue's title, priority, and assignee.`

**Turn 2 (same thread — do NOT press New Conversation):**
> `From those issues you just retrieved, which assignees have the most open items? Group them by assignee and show a count for each.`

**Why this proves context is working:** Turn 2 asks to *aggregate the Turn 1 results*. The agent cannot answer correctly without the prior issue list — it must count and group from the already-retrieved data rather than issuing a new query.

**Watch:** ConversationList (left sidebar) shows turn count incrementing to 2. Turn 2 response shows a ranked list of assignees with issue counts, derived from Turn 1 data.

**Verify persistence:** Reload the browser (Ctrl+R). ConversationList still shows the thread with its title. Click it — both turns restore with original responses intact.

---

### Scenario 5: Cross-System Synthesis — Project Delivery Risk (v6_synthesis)

**Why this prompt works:** Employee **James Anderson** (EMP-001) appears in both Jira (assigned to open issues PLAT-010, FEAT-009) and Workday (approved leave request LR-001). This is a real cross-system correlation present in the simulated data.

**Prompt:**
> `I need a project delivery risk analysis. Step 1: get all open Jira issues in todo or in_progress status — include the title, priority, and assignee name for each. Step 2: get all Workday employees who have an approved leave request — include the employee's full name and their leave dates. Step 3: cross-reference the two results and identify any Jira issue assignees who are currently on approved Workday leave. Flag these as delivery risks since the developer is assigned to open work but is absent.`

**Watch:** PlanTimeline shows at least 2 steps — Step 0 (`jira__list_issues`) and Step 1 (`workday__list_employees`). Synthesis fires after both complete.

**Verify:** PDF "Cross-System Insights" section includes:
- **Correlation:** James Anderson is assigned to open Jira issue(s) AND has an approved Workday leave request
- **Risk Flag:** Delivery risk — developer unavailable while carrying open work
- **Recommendation:** Reassign PLAT-010 or FEAT-009 before leave period

---

### Scenario 6: Full Supervisor + Worker Dispatch (v6)

**Prompt:**
> `Give me a complete enterprise health check across all four systems: (1) Salesforce — list all open opportunities with their stage and amount, (2) SAP — list all materials with their inventory quantity ordered by stock level, (3) Workday — show employee headcount per department with average salary, (4) Jira — show all open issues in todo or in_progress status grouped by priority. Compile everything into one executive report.`

**Watch:** NodeTracker (right panel → Activity tab) shows the supervisor→worker handoff tree:
```
Supervisor
├── salesforce_agent → Running → Done
├── sap_agent        → Running → Done
├── workday_agent    → Running → Done
└── jira_agent       → Running → Done
```
Handoff count increments from 0 → 4 as each worker is dispatched.

**Verify:** PDF contains all 4 system sections and a "Cross-System Insights" synthesis banner. SynthesisBanner (purple, top of Activity tab) shows correlation and risk flag counts.

---

### Scenario 7: Approval Timeout Demo (v6_hitl)

For a faster demo, temporarily set `APPROVAL_TIMEOUT_MIN=1` in `.env` and restart hub.

**Prompt:**
> `Update the department for Workday employee EMP-001 (James Anderson) to Product Engineering`

**Watch:**
1. ApprovalCard appears with 1-min countdown showing `update_employee` operation
2. Diff preview shows: `department_id: DEPT-001 → Product Engineering`
3. Do NOT click anything — timer turns orange at <2 min remaining
4. At expiry: label changes to "Expired — waiting for auto-reject"
5. Background sweeper fires (within 60s) — graph auto-rejects the write
6. Final message confirms: "Approval timed out and was automatically rejected"

---

### Scenario 8: Concurrent Tab Race Condition (v6_hitl)

1. Open http://localhost:3000 in **two browser tabs** simultaneously
2. In **both tabs**, send: `Create a high-priority Jira bug titled 'Authentication token expiry not handled', issue type bug, project FEAT`
3. Wait for ApprovalCard to appear in both tabs (same write, same checkpoint)
4. Click **Approve** in Tab 1 → success; account created; response appears
5. Click **Approve** in Tab 2 → **409 red banner:** "This approval was already decided in another tab."
6. Banner auto-dismisses in 5 seconds; Tab 2 shows the completed result from Tab 1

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
| **Salesforce** | 4000 | `list_accounts` `get_account` `list_opportunities` | `create_account` `update_opportunity` `log_activity` | `ping` |
| **SAP** | 4001 | `get_inventory` `list_materials` `list_vendors` `get_cost_center_spend` | `create_purchase_order` `update_inventory` | `ping` |
| **Workday** | 4002 | `get_employee` `list_employees` `get_payroll_summary` | `create_leave_request` `update_employee` | `ping` |
| **Jira** | 4003 | `list_issues` `get_issue` `list_sprints` | `create_issue` `update_issue_status` `add_comment` | `ping` |

> **All 10 write tools require human approval** when `HUB_MODE=v6_hitl`+.  
> `graph/tool_registry.py` classifies all 32 tools — LLM misclassification cannot bypass the gate.

---

## MCP Inspector (Visual Debugging)

```powershell
npx @modelcontextprotocol/inspector
```

Connect to any MCP server to browse tools, call them manually, and inspect payloads:
- Salesforce: `http://localhost:4000/mcp`
- SAP: `http://localhost:4001/mcp`
- Workday: `http://localhost:4002/mcp`
- Jira: `http://localhost:4003/mcp`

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

Full interactive docs: **http://localhost:5000/docs**

---

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Hub health `degraded` | MCP servers not started | Run `start_mcp_servers.ps1`; call `/api/health/refresh` |
| `32/32` but tool calls fail | Code changed — servers need restart | Restart MCP servers (no auto-reload) |
| PDF not generated | xhtml2pdf error | Check hub-backend logs |
| `401 Unauthorized` | Invalid OpenAI key | Update `OPENAI_API_KEY` in `.env`; restart hub |
| DB connection refused | PostgreSQL not reachable | Verify PostgreSQL is running on port **5432**; check `DATABASE_URL` and `LANGGRAPH_CHECKPOINT_URL` in `.env` |
| `No module named 'fastmcp'` | Local MCP using system Python | Set `LOCAL_MCP_COMMAND` to hub-backend `.venv\Scripts\python.exe` absolute path in `.env` |
| Local MCP shows 0 tools (27/32) | `LOCAL_MCP_COMMAND` not set | Set it to hub venv Python; restart hub |
| `No module named 'langchain_core.messages.content'` | `langchain-core` downgraded to 0.3.x by pip | In hub venv: `pip install "langchain-core>=1.0.0" "langchain-mcp-adapters>=0.3.0" --upgrade`, then pin langgraph back: `pip install langgraph==0.6.11 langgraph-supervisor==0.0.31 --no-deps` |
| Frontend blank screen | Hub backend not running | Start hub-backend on :5000 first |
| `checkpointer: false` | Wrong checkpoint URL | Check `LANGGRAPH_CHECKPOINT_URL` in `.env` |
| ApprovalCard missing | Wrong `HUB_MODE` | Set `HUB_MODE=v6_hitl` or higher |
| PlanTimeline missing | Wrong `HUB_MODE` | Set `HUB_MODE=v6_planexec` or higher |
| `409 checkpoint_stale` | Two tabs approved same write | Expected — reload the other tab |
| `hub.pending_approvals not found` | Hub migrations not run | Run `python run_migrations.py` in `apps\hub-backend` |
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

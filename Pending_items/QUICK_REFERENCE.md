# DataHarmony-AI — Quick Reference & Operations Guide

**System Name:** DataHarmony-AI  
**Version:** 1.0 - Feature 006 Complete  
**Status:** ✅ Operational (Core scenarios working)  
**Last Tested:** 2026-07-28

---

## System At A Glance

```
┌─────────────────────────────────────────────────────────────────┐
│                   DataHarmony-AI Architecture                   │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Frontend Layer (React + Vite)                                 │
│  ├─ Hub Dashboard        :3000  ← Main AI interface            │
│  ├─ Salesforce CRM       :3001  ← Live data grid               │
│  ├─ SAP ERP              :3002  ← Live data grid               │
│  ├─ Workday HRM          :3003  ← Live data grid               │
│  └─ Jira PM              :3004  ← Live data grid               │
│                                                                 │
│  Backend Orchestration (FastAPI + LangGraph)                   │
│  ├─ Hub Backend          :5000  ← AI Agent Hub                 │
│  ├─ Salesforce Sim       :5001  ← Business system              │
│  ├─ SAP Sim              :5002  ← Business system              │
│  ├─ Workday Sim          :5003  ← Business system              │
│  └─ Jira Sim             :5004  ← Business system              │
│                                                                 │
│  Data Integration (Model Context Protocol)                     │
│  ├─ Salesforce MCP       :4000  ← 7 tools                      │
│  ├─ SAP MCP              :4001  ← 7 tools                      │
│  ├─ Workday MCP          :4002  ← 6 tools                      │
│  ├─ Jira MCP             :4003  ← 7 tools                      │
│  └─ Local MCP            stdio  ← 5 tools                      │
│                          Total: 32/32 tools                    │
│                                                                 │
│  Persistence (PostgreSQL)                                      │
│  └─ Database             :5433  ← Conversations, Reports       │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## One-Command Startup

```powershell
cd "c:\Mani\AI Projects\AgenticAI_With_MCP_for_Report_Generation"
.\start_all.ps1
```

**What it does:**
1. ✅ Checks PostgreSQL running on 5433
2. ✅ Starts 4 enterprise backends (5001-5004)
3. ✅ Starts 4 MCP servers (4000-4003)
4. ✅ Starts hub backend (5000)
5. ✅ Starts 5 frontends (3000-3004)
6. ✅ Opens 10 browser tabs (5 UIs + 5 API docs)
7. ✅ Displays final status and port map

**Options:**
```powershell
.\start_all.ps1 -SkipBrowser      # No browser tabs
.\start_all.ps1 -BackendsOnly     # Backends + MCP + Hub only
.\start_all.ps1 -OpenInspector    # Also launch MCP Inspector
```

**Expected Output:**
```
=== System Ready ===
  PORT SCHEME
  Frontends   3000  Hub Dashboard (main UI)
  ...
  Backends    5000  Hub Backend  (/docs)
  ...
  HUB_MODE: v6
```

---

## Health Check

```powershell
Invoke-RestMethod http://localhost:5000/api/health | ConvertTo-Json
```

**Healthy Response:**
```json
{
  "status": "ok",
  "total_tools_available": 32,
  "total_tools_expected": 32,
  "checkpointer": {"connected": true}
}
```

---

## Key URLs

| Purpose | URL | Notes |
|---------|-----|-------|
| **Hub Dashboard** | http://localhost:3000 | Main AI chat interface |
| **Salesforce UI** | http://localhost:3001 | Live Accounts, Opportunities, Activities |
| **SAP UI** | http://localhost:3002 | Live Materials, Vendors, POs |
| **Workday UI** | http://localhost:3003 | Live Employees, Leave, Payroll |
| **Jira UI** | http://localhost:3004 | Live Issues, Sprints, Boards |
| **Hub API Docs** | http://localhost:5000/docs | Swagger — all 12 endpoints |
| **SF API Docs** | http://localhost:5001/docs | Swagger — simulated backend |
| **SAP API Docs** | http://localhost:5002/docs | Swagger — simulated backend |
| **WD API Docs** | http://localhost:5003/docs | Swagger — simulated backend |
| **Jira API Docs** | http://localhost:5004/docs | Swagger — simulated backend |
| **SF MCP** | http://localhost:4000/sse | FastMCP endpoint |
| **SAP MCP** | http://localhost:4001/sse | FastMCP endpoint |
| **WD MCP** | http://localhost:4002/sse | FastMCP endpoint |
| **Jira MCP** | http://localhost:4003/sse | FastMCP endpoint |

---

## Feature Matrix by HUB_MODE

| Feature | legacy | v6_memory | v6_hitl | v6_planexec | v6_synthesis | v6 |
|---------|--------|-----------|---------|-------------|--------------|-----|
| Read Reports | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| PDF Generation | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Multi-System Query | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Persistent Memory | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Write Approvals | ❌ | ❌ | ✅ | ✅ | ✅ | ❌* |
| Plan-Execute UI | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Cross-System Synthesis | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ |
| Supervisor + Workers | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |

*v6 mode executes writes directly without approval gate

---

## Changing HUB_MODE

**To Enable a Feature:**

```powershell
# 1. Edit the .env file
code apps\hub-backend\.env

# Find and change:
# HUB_MODE=v6
# To:
# HUB_MODE=v6_hitl

# 2. Restart hub backend
cd apps\hub-backend
& ".venv\Scripts\python.exe" run_hub.py

# 3. Wait 20-30s for LangGraph recompilation
# 4. Test the new feature
```

**No migration needed** — just set HUB_MODE and restart.

---

## Testing Prompts

### ✅ Scenario 1: Simple Read Report (all modes)
```
Show me all Salesforce accounts with their industry and annual revenue
```
**Expected:** 
- Report generated
- PDF downloaded
- Report archived in "Reports" tab

### ✅ Scenario 2: Multi-System Query (all modes)
```
List all Workday employees and show me SAP materials with low stock
```
**Expected:**
- Combined report from 2 systems
- Larger PDF (13KB+)
- Both datasets in single report

### ⚠️ Scenario 3: Write Approval (v6_hitl+ only)
```
Create a new Salesforce account for Acme Corp with annual revenue of $2,500,000
```
**Expected:**
- ApprovalCard appears
- Diff preview shows new record
- Buttons: Approve / Reject / Modify
- 15-minute countdown
- *Only works in v6_hitl mode*

### ⚠️ Scenario 4: Multi-Turn Memory (v6_memory+ only)
**Turn 1:**
```
Show me all SAP materials
```
**Turn 2 (same thread):**
```
Now filter that to only items with quantity less than 100
```
**Expected:**
- AI understands "that" = SAP materials from Turn 1
- ConversationList shows turn count
- Browser reload restores full history

### ⚠️ Scenario 5: Cross-System Synthesis (v6_synthesis or v6)
```
For each Salesforce opportunity over $500,000 in Q3, check if the assigned 
rep has an active Workday leave request and flag at-risk deals
```
**Expected:**
- "Cross-System Insights" section in PDF
- Risk analysis
- Correlation findings
- At-risk deal flags

---

## Monitoring During Operation

### Check Event Stream
Right panel of hub dashboard shows:
- **Activity tab:** Node execution log
- **Events tab:** Real-time SSE events (badge count)
- **Reports tab:** Generated PDFs with download links

### Verify MCP Connections
Health endpoint shows:
```json
"mcp_servers": {
  "salesforce": {"connected": true, "tools": 7},
  "sap": {"connected": true, "tools": 7},
  "workday": {"connected": true, "tools": 6},
  "jira": {"connected": true, "tools": 7},
  "local": {"connected": true, "tools": 5}
}
```

### Watch Conversation Memory
PostgreSQL stores:
- `hub.conversations` — chat threads
- `hub.langgraph_checkpoints` — execution checkpoints
- `hub.report_archive` — generated PDFs

Query example:
```sql
SELECT * FROM hub.conversations ORDER BY created_at DESC LIMIT 1;
```

---

## Troubleshooting

### "Hub Offline" Message in Dashboard

**Fix:**
```powershell
# 1. Wait 10 more seconds (initialization)
# 2. Refresh browser (Ctrl+R)
# 3. Check health:
Invoke-RestMethod http://localhost:5000/api/health

# If 500 error:
# Check hub-backend console for crash logs
# Restart hub backend
```

### MCP Server Shows "Not Connected"

**Fix:**
```powershell
# Click "Refresh" health check:
Invoke-RestMethod http://localhost:5000/api/health/refresh -Method Post

# If still disconnected:
# Restart the specific MCP:
cd mcp_servers/salesforce
python server.py
```

### Report Not Generating

**Fix:**
1. Verify OpenAI API key in `.env`:
   ```powershell
   Get-Content apps\hub-backend\.env | Select-String OPENAI
   ```
2. Check Hub Backend logs for errors
3. Verify all 4 backends healthy (health endpoints)
4. Try simpler query: "Show me Salesforce accounts"

### Browser Tabs Not Opening

**Fix:**
```powershell
# Manual open
# Hub: http://localhost:3000
# Docs: http://localhost:5000/docs
# etc.
```

---

## Performance Baseline

| Operation | Time | Notes |
|-----------|------|-------|
| Startup (cold) | ~60s | All services + LangGraph init |
| Hub backend init | ~40-50s | Includes MCP pool setup |
| Simple read report | ~3-5s | PDF generation + streaming |
| Multi-system query | ~8-15s | 2+ system orchestration |
| Write approval | ~2-3s | ApprovalCard appears |
| Browser reload + memory restore | <1s | Thread loads from PostgreSQL |

---

## Database Management

### View Conversations
```powershell
$conn = New-Object System.Data.SqlClient.SqlConnection
$conn.ConnectionString = "Server=localhost,5433;Database=mcp_demo;User ID=Mani;Password=Mani@pg01"
$conn.Open()
# Query: SELECT COUNT(*) FROM hub.conversations
```

### Clear Conversation History
```sql
-- PostgreSQL
DELETE FROM hub.conversations;
DELETE FROM hub.langgraph_checkpoints;
DELETE FROM hub.report_archive;
```

### Backup Reports
```powershell
# Reports stored in database
# Export via:
Invoke-RestMethod http://localhost:5000/api/reports -Method Get | 
  ConvertTo-Json | Out-File reports_export.json
```

---

## Common Operations

### Stop All Services
```powershell
Get-Process python,node | Stop-Process -Force
```

### Restart Individual Service
```powershell
# Hub Backend
cd apps\hub-backend
& ".venv\Scripts\python.exe" run_hub.py

# Salesforce Backend
cd apps\salesforce-backend
& ".venv\Scripts\python.exe" -m uvicorn main:app --port 5001

# Frontend
cd apps\hub-frontend
npm run dev
```

### View Logs
Each service logs to its terminal window:
- Look for errors after "Uvicorn running on"
- Scroll up to see full startup sequence

### Reset Database
```powershell
python setup_db.py
```

---

## Architecture Decisions

### Port Scheme
- **3000-3004:** React Frontends (Vite dev server)
- **4000-4003:** MCP Servers (FastMCP + SSE)
- **5000-5004:** Backends (FastAPI)
- **5433:** PostgreSQL (non-standard port to avoid conflicts)

### MCP Over HTTP/SSE
- Supports long-lived connections
- Enables real-time streaming responses
- Works with cloud deployment models

### Persistent Memory with PostgreSQL
- LangGraph checkpointer backed by PostgreSQL
- Survives browser reload
- Conversation history archived

### Supervisor-Worker Pattern (v6)
- 1 Supervisor agent (routes queries)
- 5 Worker agents (Salesforce, SAP, Workday, Jira, Synthesis)
- Automatic task delegation
- Parallel execution where possible

---

## Support & Documentation

### Key Files
- [README.md](../README.md) — Architecture & setup
- [AGENTS.md](../AGENTS.md) — Agent instructions
- [TESTING_RESULTS.md](./TESTING_RESULTS.md) — Test outcomes
- [PENDING_ITEMS.md](./PENDING_ITEMS.md) — Implementation tasks

### Configuration
- [apps/hub-backend/.env](../apps/hub-backend/.env) — Hub settings
- [apps/hub-backend/settings.py](../apps/hub-backend/settings.py) — Defaults

### API Reference
- Hub Backend Swagger: http://localhost:5000/docs
- All backends have `/docs` endpoints

---

**Last Updated:** 2026-07-28  
**System Status:** ✅ Operational  
**Known Issues:** See PENDING_ITEMS.md

For detailed testing procedures, see TESTING_RESULTS.md and PENDING_ITEMS.md in this directory.

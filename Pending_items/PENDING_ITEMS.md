# DataHarmony-AI — Pending Implementation Items

**Last Updated:** 2026-07-29 (Groups A, B, C implemented)  
**Test Suite Status:** 241/241 passing  
**Scenarios Tested:** 1 ✅ 2 ✅ 3 ✅ 4 ✅ 5 ⚠️ (infrastructure works; live multi-system correlation pending)

---

## Completed Items (removed from this list)
The following were completed during the 007-5-5-readiness sprint and during live testing on 2026-07-28:
- ~~Enable HITL Write Approval~~ → ✅ Done (`HUB_MODE=v6_hitl` set + `tool_choice="required"` fix in `data_gathering.py`)
- ~~Test Multi-Turn Memory Persistence~~ → ✅ Done (tested live, `turn_count=2` confirmed in DB)
- ~~Increase Hub Backend Startup Timeout~~ → ✅ Done (`start_all.ps1` changed to 60s timeout)
- ~~Update Frontend Header to "DataHarmony-AI"~~ → ✅ Done (`Dashboard.tsx` updated)
- ~~Investigate Plan-Execute Timeline UI~~ → ✅ Done (correctly wired; requires `HUB_MODE=v6_planexec+`)
- ~~Fix wrong ports across all docs~~ → ✅ Done (8010–8013→4000–4003, 8005→5000, 5173→3000 everywhere)
- ~~Improve README test scenarios~~ → ✅ Done (all 8 scenarios updated with verified prompts and real data)
- ~~Create TESTING_GUIDE.md~~ → ✅ Done (`specs/007-5-5-readiness/TESTING_GUIDE.md`)
- ~~GROUP A: Chat markdown rendering (A1) + PDF footer branding (A2)~~ → ✅ Done (react-markdown + all 4 template files fixed, confirmed 'Agentic AI Hub' gone from PDFs)
- ~~GROUP B: Report quality (B1 data narrative, B2 section titles, B3 Title Case headers, B4 truncation note)~~ → ✅ Done (confirmed live via pypdf: '20 records · showing first 6 columns.')
- ~~GROUP C: LLM cost (C1 dup classify removed, C2 analysis short-circuit, C3 gpt-4o-mini tiering, C4 token budgets)~~ → ✅ Done (all 4/4 live scenarios pass, 241/241 unit tests pass)

---

## GROUP D: Cross-System Synthesis — Live Validation

### D1: Validate Real Jira + Workday Cross-System Correlation
**Priority:** MEDIUM  
**Status:** Infrastructure ✅ — live multi-system plan not yet confirmed  
**Effort:** 30 minutes (live test with running hub in `HUB_MODE=v6_synthesis`)

**Background:** The `synthesis_findings` SSE event fires correctly, but tests show only one system (Salesforce or Jira) being queried — causing `skipped=True`. The planner must be prompted to create a 2-step plan.

**Confirmed real cross-system correlation in simulated data:**
- `James Anderson` (EMP-001) is assigned to open Jira issues `PLAT-010` and `FEAT-009`
- `James Anderson` (EMP-001) has approved Workday leave request `LR-001`
- This IS a real detectable correlation waiting to be surfaced

**Verified prompt to use** (from README Scenario 5):
```
I need a project delivery risk analysis. Step 1: get all open Jira issues in todo 
or in_progress status — include the title, priority, and assignee name for each. 
Step 2: get all Workday employees who have an approved leave request — include the 
employee's full name and their leave dates. Step 3: cross-reference the two results 
and identify any Jira issue assignees who are currently on approved Workday leave. 
Flag these as delivery risks.
```

**Acceptance Criteria:**
- Both Jira AND Workday queried in the plan (2 plan steps)
- `synthesis_findings.skipped = False`
- `correlation_count >= 1` (James Anderson identified in both systems)
- PDF contains "Cross-System Insights" section with real correlation finding
- `risk_flag_count >= 1` for Jira issues assigned to James Anderson

---

## GROUP E: Role-Based Access Control (New Feature)

### E1: Executive vs Associate User Types
**Priority:** HIGH  
**Spec-Kit:** 010-rbac-user-types  
**Effort:** 1–2 weeks

**Description:** Currently zero authentication and zero user identity. All requests treated identically. A production system requires at minimum two user personas:

| Feature | Executive | Associate |
|---------|-----------|-----------|
| Read reports (all systems) | ✅ | ✅ |
| Create / Update / Delete data | ❌ Blocked at intent level | ✅ (with HITL gate) |
| View all users' conversations | ✅ | ❌ Own threads only |
| Override HITL approvals | ✅ | ❌ |
| Access dashboard + all features | ✅ | ✅ |

**Key behaviour:** If an Associate submits a write prompt, the system detects `write_update` intent, checks `state.user_role`, and responds before any tool call:
> *"You don't have write access. Please contact your administrator to submit this request."*

**Implementation approach:**
1. JWT in `Authorization: Bearer <token>` header on `/api/chat`
2. Role (`executive` | `associate`) decoded into `GraphState.user_role`
3. `classify_intent()` receives role context in system prompt
4. `gate_write_tool_call()` blocks writes for Executive role at structural level
5. Frontend: login page, role badge in header, conditional UI elements

**Files to Change:**
- `apps/hub-backend/schemas.py` — add `user_id`, `user_role` to `ChatRequest`
- `apps/hub-backend/graph/state.py` — add `user_role: str` field
- `apps/hub-backend/graph/classifier.py` — inject role context
- `apps/hub-backend/graph/approval_gate.py` — enforce role-based write blocking
- `apps/hub-backend/routers/chat.py` — extract and validate JWT
- `apps/hub-frontend/src/` — login page, role badge, conditional write UI

---

## GROUP F: Observability Improvements

### F1: Individual MCP Tool Call Spans Missing
**Priority:** MEDIUM  
**Spec-Kit:** 012-observability-upgrade  
**Effort:** 2 hours

**Problem:** All N tool calls inside `data_gathering_agent` share a single OTel span (`hub.agent.data_gathering`). Individual tool latencies and errors are invisible in traces.

**Fix:**
```python
# In data_gathering.py, wrap each tool.ainvoke():
with tracer.start_as_current_span(f"hub.tool.{tool_name}") as tool_span:
    tool_span.set_attribute("tool.name", tool_name)
    tool_span.set_attribute("tool.system", system)
    result = await tool.ainvoke(tool_args)
    tool_span.set_attribute("tool.success", True)
```

**Files to Change:**
- `apps/hub-backend/agents/data_gathering.py`

---

### F2: Trace Logs Are In-Memory Only (Lost on Hub Restart)
**Priority:** MEDIUM  
**Spec-Kit:** 012-observability-upgrade  
**Effort:** 3 hours

**Problem:** `trace_store` in `main.py` is a plain Python dict. Lost on every hub restart. `GET /api/traces/{trace_id}` returns 404 after any restart.

**Fix:** Persist to `hub.trace_logs` PostgreSQL table with 30-day TTL.

**Files to Change:**
- `apps/hub-backend/main.py` — replace dict with async DB writes
- `apps/hub-backend/routers/traces.py` — query from DB instead of dict
- `apps/hub-backend/alembic/` — migration adding `hub.trace_logs`

---

### F3: No Metrics Endpoint
**Priority:** LOW  
**Spec-Kit:** 012-observability-upgrade  
**Effort:** 3 hours

**Problem:** No way to observe request throughput, error rates, or usage trends.

**Implement:** `GET /api/metrics`:
```json
{
  "requests_24h": 47,
  "avg_latency_ms": 12400,
  "error_rate_pct": 2.1,
  "reports_generated_7d": 23,
  "conversations_active": 8,
  "tool_errors_24h": {"salesforce": 0, "sap": 1, "workday": 0, "jira": 0}
}
```

**Files to Add:**
- `apps/hub-backend/routers/metrics.py`

---

### F4: Token Usage Not Tracked Per Session
**Priority:** MEDIUM  
**Spec-Kit:** 012-observability-upgrade  
**Effort:** 2 hours

**Problem:** No visibility into how many tokens (and therefore cost) each conversation consumes.

**Fix:** Use LangChain `get_openai_callback()` to capture `prompt_tokens` + `completion_tokens` per agent call. Store aggregated in `hub.conversations.token_usage JSONB`.

**Files to Change:**
- `apps/hub-backend/agents/data_gathering.py` — callback wrapper
- `apps/hub-backend/agents/report_compiler.py` — callback wrapper
- `apps/hub-backend/models.py` — add `token_usage` JSONB column
- `apps/hub-backend/schemas.py` — expose in `ConversationResponse`

---

## GROUP G: AI Quality & Safety

### G1: Response Feedback Mechanism (👍/👎)
**Priority:** MEDIUM  
**Spec-Kit:** 013-feedback-and-grounding  
**Effort:** 1 day

**Description:** No way for users to signal whether a response was helpful. Without feedback there is no continuous improvement loop.

**Implement:**
- 👍/👎 buttons below each `agent_message` in ChatPanel
- `POST /api/feedback` — stores `{thread_id, message_index, rating, comment}`
- `hub.feedback` table in PostgreSQL

**Files to Change:**
- `apps/hub-frontend/src/components/ChatPanel.tsx`
- `apps/hub-backend/routers/` — new `feedback.py`
- `apps/hub-backend/models.py` — Feedback model

---

### G2: Report Data Grounding / Source Citations
**Priority:** MEDIUM  
**Spec-Kit:** 013-feedback-and-grounding  
**Effort:** 2 hours

**Description:** Users cannot verify where report data came from. Each section should cite its exact source:
> *Source: `salesforce__list_accounts` · 15 records · 2026-07-29 14:32 UTC*

**Files to Change:**
- `apps/hub-backend/report/markdown_builder.py` — add source citation per section
- `apps/hub-backend/report/templates/read_report.md.j2` — render citation footer

---

### G3: LLM Fallback Chain
**Priority:** LOW  
**Spec-Kit:** 013-feedback-and-grounding  
**Effort:** 2 hours  
**Depends on:** GROUP C3 (model tiering)

**Description:** If GPT-4o returns 429 or 5xx, the system surfaces an error. A fallback to `gpt-4o-mini` for non-critical calls improves availability.

**Files to Change:**
- `apps/hub-backend/main.py` — build fallback with `llm.with_fallbacks([llm_mini])`

---

### G4: Prompt Injection Detection
**Priority:** MEDIUM  
**Spec-Kit:** 015-prompt-safety  
**Effort:** 3 hours

**Description:** No guard against adversarial inputs attempting to override system instructions.

**Fix:** Pre-process every user message before passing to graph:
```python
INJECTION_PATTERNS = [
    r"ignore (all |your |previous )?instructions",
    r"you are now",
    r"disregard (the |your )?(system |above |previous )",
    r"act as (a |an )?",
]

def detect_injection(message: str) -> bool:
    return any(re.search(p, message, re.IGNORECASE) for p in INJECTION_PATTERNS)
```

**Files to Change:**
- `apps/hub-backend/graph/classifier.py` — add injection guard before classification
- `apps/hub-backend/routers/chat.py` — return 400 on detected injection
- `apps/hub-frontend/src/components/ChatPanel.tsx` — display rejection message

---

## GROUP H: Productivity & Automation Features

### H1: CSV / Excel Export Alongside PDF
**Priority:** MEDIUM  
**Spec-Kit:** 014-report-automation  
**Effort:** 1 day

**Description:** Reports are PDF-only. Business users frequently need tabular data in Excel for further analysis.

**Implement:**
- `GET /api/reports/{id}/export?format=csv` — flat CSV of all data tables combined
- `GET /api/reports/{id}/export?format=xlsx` — Excel with one sheet per data section

**Files to Change:**
- `apps/hub-backend/routers/reports.py` — export endpoints
- `apps/hub-backend/report/csv_exporter.py` — new file
- `apps/hub-backend/report/excel_exporter.py` — new file
- `apps/hub-backend/requirements.txt` — add `openpyxl`

---

### H2: Scheduled / Recurring Reports
**Priority:** LOW  
**Spec-Kit:** 014-report-automation  
**Effort:** 2–3 days

**Description:** All reports are on-demand only. Production systems need scheduled automation (e.g., "every Monday 9am run the enterprise health check").

**Implement:**
- `POST /api/reports/schedule` — cron expression + prompt + notification settings
- Background task polling `hub.report_schedules` and executing via existing graph
- `hub.report_schedules` table: `schedule_id`, `cron`, `prompt`, `last_run`, `next_run`

---

### H3: Conversation Search
**Priority:** LOW  
**Spec-Kit:** 014-report-automation  
**Effort:** 1 day

**Description:** `GET /api/conversations` returns all threads chronologically with no search. Cannot find past conversations about a specific topic.

**Fix:** `GET /api/conversations?q=SAP+materials` — PostgreSQL full-text search on `hub.conversations.title` using `ts_vector`.

**Files to Change:**
- `apps/hub-backend/routers/conversations.py` — add `q` query parameter
- `apps/hub-backend/alembic/` — GIN index on title column

---

### H4: Webhook Notifications for Report Ready
**Priority:** LOW  
**Spec-Kit:** 014-report-automation  
**Effort:** 1 day

**Description:** No integration point for external systems to receive push notification when a report finishes.

**Implement:**
- `POST /api/webhooks` — register URL + secret + event types
- On `report_ready`, fire HTTP POST to registered URLs with report metadata
- `hub.webhooks` table: `webhook_id`, `url`, `secret`, `events[]`, `active`

---

## Priority Summary — Remaining Items

| ID | Item | Group | Priority | Effort |
|----|------|-------|----------|--------|
| D1 | Synthesis live multi-system validation | Validation | MEDIUM | 30m |
| E1 | RBAC / Executive + Associate users | New Feature | HIGH | 1–2w |
| F1 | Per-tool OTel spans | Observability | MEDIUM | 2h |
| F2 | Trace log persistence to DB | Observability | MEDIUM | 3h |
| F4 | Token usage tracking per session | Observability | MEDIUM | 2h |
| G1 | Response feedback 👍/👎 | AI Quality | MEDIUM | 1d |
| G2 | Report grounding / source citations | AI Quality | MEDIUM | 2h |
| G4 | Prompt injection detection | Safety | MEDIUM | 3h |
| H1 | CSV / Excel export | Productivity | MEDIUM | 1d |
| F3 | Metrics endpoint | Observability | LOW | 3h |
| G3 | LLM fallback chain | AI Quality | LOW | 2h |
| H2 | Scheduled reports | Productivity | LOW | 2–3d |
| H3 | Conversation search | Productivity | LOW | 1d |
| H4 | Webhook notifications | Productivity | LOW | 1d |

---

**Completed this session (2026-07-29):** Groups A (2 items), B (4 items), C (4 items) — 10 items total. All confirmed working via 4/4 live scenario tests + 241/241 unit tests.

**Next Recommended Sprint:** D1 (30m synthesis validation) → E1 (RBAC, biggest remaining feature) → G4 (prompt injection, quick safety win).

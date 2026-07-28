# DataHarmony-AI — 5/5 Readiness Testing Guide

**Spec ID:** 007-5-5-readiness  
**Last Updated:** 2026-07-28  
**Status:** COMPLETE  

This guide documents all 5 test scenarios required for production readiness certification, with expected outputs, verification steps, and troubleshooting procedures.

---

## Prerequisites

All services must be running before testing:

```powershell
.\start_all.ps1
```

Verify health:
```powershell
Invoke-RestMethod http://localhost:5000/api/health | ConvertTo-Json
# Expected: { "status": "ok", "total_tools_available": 32, "total_tools_expected": 32, "checkpointer": { "connected": true } }
```

---

## HUB_MODE Progression

| Mode | Scenarios Supported | Features | Recommended For |
|------|---------------------|----------|-----------------|
| `legacy` | 1, 2 | Read reports, multi-system query | Baseline demo |
| `v6_memory` | 1, 2, 4 | + Persistent memory | Multi-turn conversations |
| `v6_hitl` | 1, 2, 3, 4 | + Write approvals | Human oversight (REQ-001) |
| `v6_planexec` | 1, 2, 4 | + Plan-execute UI | Step-by-step transparency |
| `v6_synthesis` | 1, 2, 4, 5 | + Cross-system synthesis | Intelligence (REQ-003) |
| `v6` | 1, 2, 4 | Full supervisor + workers | Full feature set |

### How to Change Mode

```powershell
# 1. Edit apps/hub-backend/.env
# Change HUB_MODE line to desired value, e.g.:
#   HUB_MODE=v6_hitl

# 2. Restart hub backend
Get-Process python | Where-Object { $_.MainWindowTitle -match "hub" -or $_.Path -match "hub-backend" } | Stop-Process -Force
Start-Sleep -Seconds 2
cd apps\hub-backend
& ".venv\Scripts\python.exe" run_hub.py

# 3. Wait ~40-50s for init, then verify health
Invoke-RestMethod http://localhost:5000/api/health
```

### Recommended Testing Sequence

1. `HUB_MODE=v6_hitl` → Scenarios 1, 2, 3, 4
2. Switch to `HUB_MODE=v6_synthesis` → Scenario 5

---

## Scenario 1: Simple Read Report

**Prerequisite:** Any HUB_MODE  
**Estimated Time:** 3-5 minutes

### Prompt

> "Show me all Salesforce accounts with their industry and annual revenue"

### Expected Execution Flow

1. Message sent to hub
2. Processing indicator appears
3. Hub queries Salesforce MCP for accounts
4. LLM generates business report
5. PDF generated
6. Report link appears in chat

### Expected Outputs

- AI response text with `## Executive Summary` heading
- PDF download link in chat message
- Report appears in "Reports" tab (right panel)
- File size: 7–10 KB

### Verification Steps

1. Send prompt in hub dashboard (`http://localhost:3000`)
2. Observe processing indicator for 3–5 seconds
3. AI response text appears with executive summary
4. `📄 Download PDF Report` link appears
5. Right panel → Reports tab shows new PDF entry
6. Click link → PDF downloads
7. Open PDF: confirms Salesforce accounts data present

### Success Indicators

- ✅ AI response generated
- ✅ PDF created and downloadable
- ✅ Report file > 7 KB
- ✅ No errors in browser console

---

## Scenario 2: Multi-System Data Query

**Prerequisite:** Any HUB_MODE  
**Estimated Time:** 8-15 minutes

### Prompt

> "List all Workday employees and show me SAP materials with low stock"

### Expected Execution Flow

1. Message sent
2. Supervisor dispatches to 2 workers: Workday + SAP
3. Both queries execute
4. Results aggregated
5. Combined report generated

### Expected Outputs

- AI response with 2 data sections (Workday, SAP)
- PDF with both datasets
- File size: 12–15 KB (richer than Scenario 1)
- Events tab shows 40+ events

### Verification Steps

1. Send prompt
2. Watch Events tab — event count should increase (40+)
3. Wait 8–15 seconds for completion
4. Download PDF
5. Open PDF and verify:
   - Workday employees table present
   - SAP materials table present (filtered to low stock)
   - Both sections properly formatted

### Success Indicators

- ✅ Multi-system query executed without error
- ✅ PDF generated with both datasets
- ✅ File size 12–15 KB
- ✅ Events tab shows successful execution

---

## Scenario 3: Human-in-the-Loop Write Approval

**Prerequisite:** `HUB_MODE=v6_hitl`  
**Estimated Time:** 5-10 minutes

### Setup

```powershell
# In apps/hub-backend/.env:
# HUB_MODE=v6_hitl
# Then restart hub backend (see HUB_MODE Progression above)
```

### Prompt

> "Create a new Salesforce account for Acme Corp with annual revenue of $2,500,000"

### Expected Execution Flow

1. Message sent
2. Hub identifies write operation (create account)
3. Graph pauses at `approval_gate` node (LangGraph `interrupt()`)
4. `ApprovalCard` component rendered in chat panel
5. User reviews diff preview
6. User clicks Approve / Reject / Modify
7. Graph resumes
8. Write executes (if approved)
9. Response returned

### Expected Outputs — ApprovalCard

```
┌─────────────────────────────────────────────────────────────┐
│ ● SALESFORCE   [CREATE]   Write Approval Required           │
│                                                             │
│ "Create Salesforce account 'Acme Corp'"                     │
│                                                             │
│ Diff Preview:                                               │
│   + name: "Acme Corp"                                       │
│   + annual_revenue: 2500000                                 │
│                                                             │
│ 14:59 remaining                                             │
│                                                             │
│ [Approve]  [Reject]  [Modify]                               │
└─────────────────────────────────────────────────────────────┘
```

### Verification Steps

1. Send write request
2. ApprovalCard appears within 2–3 seconds
3. Verify diff preview shows:
   - Account name: "Acme Corp"
   - Annual revenue: 2500000
4. Click **[Approve]**
5. Verify response shows: "Account created successfully"
6. In Salesforce UI (`http://localhost:3001`):
   - New account appears in Accounts tab
   - Reload page → account persists

### Approval Alternatives

| Button | Behaviour |
|--------|-----------|
| **Approve** | Write executes with original args |
| **Reject** | Operation skipped; "rejected by user" message |
| **Modify** | JSON editor opens; user edits fields; re-approve |

### Success Indicators

- ✅ ApprovalCard renders correctly
- ✅ Diff preview shows accurate proposed data
- ✅ Approve creates account in database
- ✅ Data persists after Salesforce UI reload
- ✅ Reject blocks write
- ✅ 15-minute countdown visible

---

## Scenario 4: Multi-Turn Conversation Memory

**Prerequisite:** `HUB_MODE=v6_memory` or higher  
**Estimated Time:** 5-10 minutes

### Turn 1 Prompt

> "Show me all SAP materials"

### Turn 2 Prompt (same thread, do NOT start a new conversation)

> "Now filter that to only items with quantity less than 100"

### Expected Execution Flow

- Turn 1: SAP materials query → response + PDF generated
- Turn 2: AI resolves "that" = SAP materials from Turn 1; returns filtered subset without re-querying

### Expected Outputs

- Turn 1: SAP materials list + PDF
- Turn 2: Filtered materials (qty < 100) + PDF
- `ConversationList` (left sidebar) shows 1 thread with turn count ≥ 2
- Both PDFs in Report Archive

### Verification Steps

1. Send Turn 1 prompt; wait for response + PDF
2. Send Turn 2 prompt **in the same chat thread**
3. Verify Turn 2 response:
   - Shows only materials with qty < 100
   - References "filtered results" or "as requested"
4. Check ConversationList (left sidebar):
   - Thread listed with turn count
5. Browser reload (`Ctrl+R`):
   - Page reloads and ConversationList restores saved threads
   - Click thread → full conversation (both turns) visible

### Success Indicators

- ✅ Turn 2 uses Turn 1 context ("that" resolved correctly)
- ✅ ConversationList shows thread with turn count
- ✅ Browser reload restores full conversation history
- ✅ No errors in browser console
- ✅ PostgreSQL stores checkpoints (optional DB verify)

---

## Scenario 5: Cross-System Synthesis & Intelligence

**Prerequisite:** `HUB_MODE=v6_synthesis` or `v6`  
**Estimated Time:** 20-30 minutes

### Prompt

> "For each Salesforce opportunity over $500,000 in Q3 (July-September 2026), check if the assigned sales rep has an active Workday leave request during that same period, and flag any at-risk deals where the rep is unavailable."

### Expected Execution Flow

1. Supervisor queries Salesforce for opportunities (amount > $500K, Q3 2026)
2. Identifies assigned sales reps per opportunity
3. Queries Workday for leave requests by rep name
4. Cross-references rep leave dates vs. opportunity timeframe
5. Synthesis engine identifies overlaps
6. Risk flags generated for at-risk deals
7. Combined report with cross-system insights generated

### Expected Outputs

PDF sections:
1. Executive Summary
2. Salesforce Opportunities (filtered > $500K, Q3)
3. Workday Leave Requests (cross-referenced by rep)
4. **Cross-System Insights** ← key section
   - Correlation analysis
   - Risk identification
   - At-risk deals summary
5. Recommended Actions

### Verification Steps

1. Send synthesis query
2. Wait 20–30 seconds for multi-system orchestration
3. Watch Events tab (should show 60+ events)
4. Click PDF download link when it appears
5. Open PDF and verify:
   - Multiple sections present
   - Opportunity data from Salesforce
   - Leave data from Workday
   - "Cross-System Insights" section present
   - Risk flags clearly marked
   - File size > 15 KB

### Success Indicators

- ✅ Query executes without errors
- ✅ Data from both systems included
- ✅ "Cross-System Insights" section present in PDF
- ✅ Risk flags correctly identified
- ✅ Correlation analysis logical and accurate
- ✅ PDF file size > 15 KB

---

## Troubleshooting Guide

### "Hub Offline" in Dashboard

**Symptom:** Header shows "Hub offline"

**Steps:**
1. Check `http://localhost:5000/api/health` in browser
2. If error: restart hub backend
3. If OK: refresh browser page (`Ctrl+R`); wait 10 seconds

---

### ApprovalCard Not Appearing

**Symptom:** Write request sent but no approval UI appears

**Check:**
```powershell
# Verify correct mode
Select-String "HUB_MODE" apps\hub-backend\.env
# Must show: HUB_MODE=v6_hitl
```

**Steps:**
1. Confirm `HUB_MODE=v6_hitl` in `.env`
2. Restart hub backend (mode changes require restart)
3. Check browser console (F12) for errors

---

### Multi-Turn Context Not Working

**Symptom:** Turn 2 doesn't reference Turn 1 context

**Steps:**
1. Verify checkpointer connected: `Invoke-RestMethod http://localhost:5000/api/health`
2. Ensure `"checkpointer": {"connected": true}` in response
3. Confirm you're sending Turn 2 in the **same thread** (not starting a new conversation)
4. Check browser console for errors

---

### Reports Not Generating

**Symptom:** Message sent but no PDF link appears

**Steps:**
1. Verify `OPENAI_API_KEY` is valid in `apps/hub-backend/.env`
2. Check all MCP servers: `Invoke-RestMethod http://localhost:5000/api/health`
3. Verify `total_tools_available: 32`
4. Try a simple query first: "Show Salesforce accounts"
5. Check hub-backend console for error messages

---

### Synthesis Section Missing from PDF

**Symptom:** Multi-system query runs but PDF lacks "Cross-System Insights"

**Check:**
```powershell
Select-String "HUB_MODE" apps\hub-backend\.env
# Must show: HUB_MODE=v6_synthesis OR HUB_MODE=v6
```

**Note:** Synthesis is intentionally skipped for single-system queries — this is by design (see `agents/synthesis.py` FR-403).

---

### Live-Polling Too Slow (> 10 seconds)

**Symptom:** Write operation completes but enterprise UI takes > 10 seconds to update

**Steps:**
1. Check database query performance: `Invoke-RestMethod http://localhost:5001/api/health`
2. Verify network latency (ping localhost)
3. Enterprise frontends poll every 3 seconds by default
4. Check enterprise backend logs for slow queries

---

## Automated Test Suite

Run all tests without live services:

```powershell
cd apps\hub-backend; .venv\Scripts\activate

# Full suite (241 tests)
pytest tests/unit/ tests/integration/ tests/contract/ tests/e2e/ --ignore=tests/unit/test_pdf_generator.py -q

# Phase 1 specific tests
pytest tests/unit/test_write_approval.py -v        # HITL gate (20 tests)
pytest tests/integration/test_write_approval_flow.py -v  # HITL flows (9 tests)
pytest tests/integration/test_multi_turn_memory.py -v    # Memory (8 tests)
pytest tests/unit/test_synthesis_grouping.py -v    # Synthesis models (18 tests)
pytest tests/unit/test_synthesis_skip.py -v        # Synthesis skip logic (8 tests)
pytest tests/e2e/test_hub_mode_matrix.py -v        # HUB_MODE matrix (27 tests)
```

Expected result: **241 passed**

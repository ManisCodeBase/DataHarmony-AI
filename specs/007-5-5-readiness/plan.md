# DataHarmony-AI — 5/5 Readiness Implementation Plan

**Spec ID:** 007-5-5-readiness  
**Plan Version:** 1.0  
**Total Effort:** ~115 minutes  
**Target Completion:** 2026-07-28 EOD  

---

## Overview

This plan breaks down the 8 requirements into executable phases with clear dependencies and rollback procedures. Each phase can be executed independently after its prerequisites are met.

---

## Phase 1: Feature Validation (40 minutes)
**Goal:** Test all 5 scenarios to ensure feature completeness  
**Blockers:** None (prerequisites already met)

### 1.1 — HITL Write Approval Testing (REQ-001)
**Duration:** 15 minutes  
**Complexity:** MEDIUM

**Prerequisites:**
- Hub backend running on port 5000 ✅
- All MCP servers connected ✅

**Execution Steps:**
1. Edit `apps/hub-backend/.env`: Change `HUB_MODE=v6` to `HUB_MODE=v6_hitl`
2. Restart hub backend (kill existing process, restart)
3. Wait 40s for LangGraph recompilation
4. Send write request: "Create new Salesforce account for Acme Corp with $2.5M revenue"
5. Verify ApprovalCard appears with:
   - Diff preview showing new record
   - Approve/Reject/Modify buttons
   - 15-minute countdown
6. Click Approve → Watch account creation complete
7. Verify account appears in enterprise UI

**Success Criteria:**
- ✅ ApprovalCard renders without errors
- ✅ Diff preview shows proposed data
- ✅ Approval action completes successfully
- ✅ Write persists to database

**Rollback:**
```powershell
# Set HUB_MODE back to v6
# Restart hub backend
```

**Responsible:** Agent (will execute)

---

### 1.2 — Multi-Turn Memory Testing (REQ-002)
**Duration:** 10 minutes  
**Complexity:** LOW

**Prerequisites:**
- PostgreSQL checkpointer connected ✅
- Hub frontend responsive ✅

**Execution Steps:**
1. In hub dashboard (localhost:3000)
2. **Turn 1:** Send "Show me all SAP materials"
3. Wait for response and PDF generation
4. **Turn 2:** Send "Now filter that to only items with quantity less than 100"
5. Observe AI understands "that" = SAP materials from Turn 1
6. Check ConversationList shows turn count
7. Browser reload (Ctrl+R)
8. Click conversation thread in sidebar
9. Verify full history restored

**Success Criteria:**
- ✅ Turn 2 uses context from Turn 1
- ✅ ConversationList shows conversation thread
- ✅ Browser reload restores history
- ✅ No errors in console

**Rollback:** None (read-only testing)

**Responsible:** Agent (will execute)

---

### 1.3 — Cross-System Synthesis Testing (REQ-003)
**Duration:** 15 minutes  
**Complexity:** MEDIUM

**Prerequisites:**
- HUB_MODE determined (v6 or v6_synthesis)
- Hub backend running

**Execution Steps:**
1. Check `apps/hub-backend/.env` for current HUB_MODE
   - If v6_hitl from REQ-001, first test needs switching back or testing in v6_synthesis
2. Send complex query: "For each Salesforce opportunity over $500,000 in Q3, check if the assigned rep has an active Workday leave request and flag at-risk deals"
3. Wait for report generation (15-20s)
4. Download PDF
5. Verify PDF contains:
   - Opportunity data from Salesforce
   - Leave data from Workday
   - "Cross-System Insights" section
   - Risk flags for at-risk deals
   - Correlation analysis
6. Check PDF file size > 12KB

**Success Criteria:**
- ✅ Report includes multi-system data
- ✅ "Cross-System Insights" section present
- ✅ Risk flags correctly identified
- ✅ PDF file size adequate

**Rollback:** None (read-only testing)

**Responsible:** Agent (will execute)

---

## Phase 2: Configuration Fixes (35 minutes)
**Goal:** Resolve minor configuration and UI issues  
**Blockers:** None (independent of phase 1)

### 2.1 — Hub Backend Startup Timeout (REQ-004)
**Duration:** 5 minutes  
**Complexity:** LOW

**Prerequisites:**
- start_all.ps1 accessible

**Execution Steps:**
1. Open `start_all.ps1` in editor
2. Find line: `Wait-Port 5000 "Hub Backend :5000" 30`
3. Replace with: `Wait-Port 5000 "Hub Backend :5000" 60`
4. Also update message line to indicate 40-50s wait time
5. Save file
6. Test by running: `.\start_all.ps1 -BackendsOnly`
7. Verify no "[WARN]" message on hub startup

**Success Criteria:**
- ✅ No "[WARN] Hub Backend did not respond" message
- ✅ Hub still fully initializes before continuing
- ✅ No timeout occurs on normal startup

**Rollback:** Revert file to previous version

**Responsible:** Agent (will execute)

---

### 2.2 — Timeline UI Investigation (REQ-005)
**Duration:** 30 minutes  
**Complexity:** MEDIUM

**Prerequisites:**
- Understanding of React component structure

**Investigation Steps:**
1. Try Multi-System Query with HUB_MODE=v6_synthesis (or v6_planexec)
2. Observe if PlanTimeline renders in right panel
3. If not visible:
   - Check browser console for errors
   - Verify backend emits `plan_step_start`, `plan_step_end` events
   - Search codebase for `PlanTimeline.tsx` component
   - Verify component is imported in main layout
   - Check `useEventStream.ts` hook correctly filters events

**If Timeline IS visible (no action needed):**
- ✅ Feature working as designed
- ✅ Mark REQ-005 as COMPLETE

**If Timeline NOT visible (requires fix):**
1. Locate PlanTimeline component
2. Verify it's rendering step events
3. Check backend graph emits correct event types
4. Debug event stream in frontend
5. Fix component or event emission as needed

**Success Criteria:**
- ✅ PlanTimeline renders with step pills
- ✅ Each step shows pending → running → done
- ✅ Durations displayed
- ✅ No console errors

**Rollback:** No changes unless code found and fixed

**Responsible:** Agent (will investigate and fix if needed)

---

### 2.3 — Frontend Header Branding (REQ-006)
**Duration:** 10 minutes  
**Complexity:** LOW

**Prerequisites:**
- Understanding of React component structure
- Text editor access

**Execution Steps:**
1. Search codebase for "Agentic AI Hub" in frontend
2. Find file containing header text (likely `apps/hub-frontend/src/components/Header.tsx`)
3. Replace:
   - "Agentic AI Hub" → "DataHarmony-AI"
   - "Multi-Agent Enterprise System" → "Enterprise CRUD Orchestration Platform"
4. Save file
5. Frontend auto-reloads (if dev server running)
6. Verify header displays new text
7. Check all 5 frontends for consistency

**Success Criteria:**
- ✅ Hub header shows "DataHarmony-AI"
- ✅ Subtitle shows "Enterprise CRUD Orchestration Platform"
- ✅ No hardcoded old names remain
- ✅ All frontends consistent

**Rollback:** Revert file changes

**Responsible:** Agent (will execute)

---

## Phase 3: Integration Testing (20 minutes)
**Goal:** Verify live-polling and cross-system updates  
**Blockers:** Phase 1 complete (at least Scenario 3)

### 3.1 — Live-Polling Data Updates (REQ-007)
**Duration:** 20 minutes  
**Complexity:** MEDIUM

**Prerequisites:**
- Hub backend running
- Enterprise backends running (5001-5004)
- Enterprise frontends loaded (3001-3004)

**Test Setup:**
1. Open 2 browser windows side-by-side:
   - Left: Hub Dashboard (localhost:3000)
   - Right: Salesforce Frontend (localhost:3001)
2. On Salesforce Frontend, note current Accounts count

**Test Execution - Write Scenario:**
1. In Hub Dashboard, send: "Create a new Salesforce account for TechCorp with annual revenue of $5M"
2. Watch Salesforce Frontend right side:
   - Within 3-5 seconds, new account should appear
   - Live-polling should trigger data refresh
   - New row shows: Name="TechCorp", Revenue="$5M"
3. Refresh Salesforce page manually
4. Verify new account persists

**Repeat for Each System:**
- SAP: Create material with low stock
- Workday: Add new employee
- Jira: Create issue for Q3 milestone

**Success Criteria:**
- ✅ New data appears within 3-5s of write
- ✅ Live-polling refresh visible
- ✅ Data persists after page refresh
- ✅ No errors in frontend console
- ✅ All 4 systems tested successfully

**Rollback:** Delete test records manually from enterprise UIs

**Responsible:** Agent (will execute)

---

## Phase 4: Documentation (10 minutes)
**Goal:** Create comprehensive testing guide  
**Blockers:** Phases 1-3 complete (REQ-001, 002, 003)

### 4.1 — Testing Guide (REQ-008)
**Duration:** 10 minutes  
**Complexity:** LOW

**Prerequisites:**
- All scenarios executed successfully

**Deliverables:**
Create `specs/007-5-5-readiness/TESTING_GUIDE.md` with:

1. **Scenario 1: Simple Read Report**
   - Prompt
   - Expected outputs
   - Verification steps
   - Success indicators

2. **Scenario 2: Multi-System Query**
   - Prompt
   - Expected outputs
   - Verification steps
   - Success indicators

3. **Scenario 3: HITL Write Approval**
   - Prompt
   - ApprovalCard flow
   - Approve/Reject/Modify options
   - Success indicators

4. **Scenario 4: Multi-Turn Memory**
   - Two-turn sequence
   - Context preservation
   - Browser reload persistence
   - Success indicators

5. **Scenario 5: Cross-System Synthesis**
   - Complex query
   - Synthesis section expectations
   - Risk flags
   - Success indicators

6. **HUB_MODE Progression**
   - Table of modes and features
   - How to switch modes
   - Expected behavior per mode

7. **Troubleshooting Guide**
   - Common issues
   - Diagnosis steps
   - Solutions

**Success Criteria:**
- ✅ All 5 scenarios documented
- ✅ Expected outputs clearly specified
- ✅ Troubleshooting section complete
- ✅ Document is accessible and clear

**Responsible:** Agent (will create)

---

## Execution Timeline

```
Phase 1: Feature Validation (40 min)
├─ 1.1: HITL Testing          (15 min) ← Requires HUB_MODE restart
├─ 1.2: Memory Testing        (10 min) ← Parallel after 1.1
└─ 1.3: Synthesis Testing     (15 min) ← Parallel or sequential

Phase 2: Configuration Fixes (35 min)
├─ 2.1: Timeout Fix           (5 min)  ← Independent
├─ 2.2: Timeline Investigation (30 min) ← Independent
└─ 2.3: Branding Fix          (10 min) ← Independent (can run parallel to 2.1)

Phase 3: Integration Testing (20 min)
└─ 3.1: Live-Polling Testing  (20 min) ← After Phase 1

Phase 4: Documentation (10 min)
└─ 4.1: Testing Guide         (10 min) ← After Phase 1

TOTAL: 115 minutes (1.9 hours)
PARALLEL EXECUTION POSSIBLE: Yes (Phases 1.2, 1.3 can run parallel; Phase 2 items independent)
CRITICAL PATH: 1.1 (HITL restart) → 1.2/1.3 (testing) → 3.1 (integration) → 4.1 (docs)
```

---

## Mode Configuration Strategy

### Current State
- HUB_MODE=v6 (Full supervisor + workers)

### Required States
- REQ-001 (HITL): HUB_MODE=v6_hitl
- REQ-003 (Synthesis): HUB_MODE=v6_synthesis or v6

### Strategy
1. Start with HUB_MODE=v6
2. For REQ-001, switch to v6_hitl, test, report
3. For REQ-002, v6 is fine (memory included)
4. For REQ-003, check if v6 includes synthesis; if not switch to v6_synthesis
5. Final state: v6 (most feature-complete)

### Rollback at Any Time
```
HUB_MODE=v6
Restart hub backend
All scenarios 1-2 guaranteed to work
```

---

## Success Definition: 5/5 Readiness

✅ **All 5 Test Scenarios Passing:**
- Scenario 1: Simple Read Report
- Scenario 2: Multi-System Query
- Scenario 3: HITL Write Approval
- Scenario 4: Multi-Turn Memory
- Scenario 5: Cross-System Synthesis

✅ **All Configuration Issues Resolved:**
- Hub startup timeout increased
- Timeline UI verified/fixed
- Frontend branding updated

✅ **Integration Testing Complete:**
- Live-polling data updates verified
- Write operations trigger UI updates
- Data persistence confirmed

✅ **Documentation Complete:**
- Testing guide created
- Scenarios documented
- Troubleshooting guide included

✅ **System Status:**
- 32/32 MCP tools connected
- PostgreSQL checkpointer active
- All frontends responsive
- Zero critical errors in logs

---

## Checkpoints & Validation

### Checkpoint 1 (After Phase 1)
- [ ] HITL ApprovalCard appears on write request
- [ ] Multi-turn context preserved correctly
- [ ] Synthesis report includes cross-system insights
- **Readiness Level: 4/5**

### Checkpoint 2 (After Phase 2)
- [ ] Hub startup completes within 60s (no warnings)
- [ ] Timeline UI renders (or confirmed not needed)
- [ ] Frontend header shows "DataHarmony-AI"
- **Readiness Level: 4/5** (Configuration quality improved)

### Checkpoint 3 (After Phase 3)
- [ ] New data appears in enterprise UIs within 3-5s
- [ ] Live-polling refresh visible
- [ ] Data persists after page refresh
- **Readiness Level: 5/5**

### Checkpoint 4 (After Phase 4)
- [ ] Testing guide complete and accessible
- [ ] All scenarios documented
- [ ] Ready for handoff/deployment
- **Readiness Level: 5/5 + Documentation**

---

## Risk Mitigation

| Risk | Mitigation |
|------|-----------|
| Hub restart fails in v6_hitl | Have v6 config ready to rollback immediately |
| Timeline UI not found | Check component imports, verify event stream |
| Branding hardcoded in multiple places | Grep search entire codebase for old name |
| Live-polling too slow | Check database query performance, network latency |
| Memory test fails on reload | Verify PostgreSQL connection, check checkpointer logs |

---

## Next Step

→ Execute **tasks.md** following the execution sequence defined in this plan.

---

**Plan Version:** 1.0  
**Status:** READY FOR EXECUTION  
**Estimated Completion:** 2026-07-28 16:00 UTC  
**Created:** 2026-07-28 14:50 UTC

# DataHarmony-AI — Pending Implementation Items

**Generated:** 2026-07-28  
**Priority:** Follow sequential order for best results

---

## PENDING ITEM #1: Enable HITL Write Approval Testing
**Priority:** HIGH  
**Category:** Configuration / Testing  
**Effort:** 15 minutes  

### Description
Scenario 3 (HITL Write Approval) requires `HUB_MODE=v6_hitl` but system is currently in `v6` mode. Need to switch modes and re-test write operations.

### Steps
1. Edit `apps/hub-backend/.env`
2. Change:
   ```
   HUB_MODE=v6
   ```
   to:
   ```
   HUB_MODE=v6_hitl
   ```
3. Restart hub backend:
   ```powershell
   cd apps\hub-backend
   & ".venv\Scripts\python.exe" run_hub.py
   ```
4. Wait 20s for LangGraph recompilation
5. Test write scenario:
   ```
   Prompt: "Create a new Salesforce account for Acme Corp with annual revenue of $2,500,000"
   ```
6. Verify ApprovalCard appears with:
   - Diff preview showing new record
   - Approve / Reject / Modify buttons
   - 15-minute countdown timer

### Expected Outcome
- ApprovalCard renders
- Graph pauses waiting for human decision
- User can approve/reject/modify before write executes

### Files Involved
- `apps/hub-backend/.env` (change HUB_MODE)

### Acceptance Criteria
- ✅ ApprovalCard appears on write request
- ✅ Diff preview shows proposed changes
- ✅ User can Approve → write executes
- ✅ User can Reject → write skipped
- ✅ User can Modify → editor opens

---

## PENDING ITEM #2: Test Multi-Turn Memory Persistence
**Priority:** MEDIUM  
**Category:** Testing / Validation  
**Effort:** 10 minutes  

### Description
Scenario 4 (multi-turn conversation memory) infrastructure is confirmed ready, but actual user testing not completed. Need to verify:
1. Multi-turn references work correctly
2. Browser reload restores full conversation thread

### Steps
1. In hub frontend (http://localhost:3000)
2. **Turn 1:** Send: `Show me all SAP materials`
3. Wait for response and PDF generation
4. **Turn 2:** Send: `Now filter that to only items with quantity less than 100`
5. Verify AI understands "that" refers to previous SAP materials query
6. Check ConversationList sidebar shows both turns
7. Browser reload (Ctrl+R or F5)
8. Click the conversation thread in ConversationList
9. Verify full conversation history restored

### Expected Outcome
- Turn 2 response includes filtered results from Turn 1 data
- ConversationList shows conversation with 2+ turn count
- Browser reload restores thread without re-running queries
- Memory persistence confirmed via PostgreSQL checkpointer

### Files Involved
- PostgreSQL: `hub.conversations`, `hub.langgraph_checkpoints`
- Frontend: ConversationList component should auto-load threads

### Acceptance Criteria
- ✅ Multi-turn context maintained (AI understands "that")
- ✅ ConversationList shows turn count
- ✅ Browser reload restores thread
- ✅ No errors in checkpointer connection

---

## PENDING ITEM #3: Verify Cross-System Synthesis Output
**Priority:** MEDIUM  
**Category:** Testing / Validation  
**Effort:** 15 minutes  

### Description
Scenario 5 (cross-system synthesis) requires verification that synthesis-specific features generate expected output. Current mode may auto-include synthesis, but need to confirm format.

### Steps
1. **Ensure HUB_MODE=v6** (or v6_synthesis)
2. Send complex multi-system query:
   ```
   "For each Salesforce opportunity over $500,000 in Q3, 
    check if the assigned rep has an active Workday leave request 
    and flag at-risk deals"
   ```
3. Wait for report generation
4. Download PDF and verify it includes:
   - Opportunity listing
   - Leave request cross-reference
   - "Cross-System Insights" section
   - Risk flags for at-risk deals
   - Correlation analysis

### Expected PDF Sections
- Executive Summary
- Salesforce Opportunities (>$500K in Q3)
- Workday Leave Requests (cross-ref by rep)
- Cross-System Insights
  - Risk Analysis
  - Correlation Findings
  - Flags for impacted deals

### Files Involved
- `apps/hub-backend/graph/synthesis_node.py` (or report_compiler)
- Hub backend report generation pipeline

### Acceptance Criteria
- ✅ Report includes data from 2+ systems
- ✅ "Cross-System Insights" section present
- ✅ Risk flags correctly identified
- ✅ PDF file size > 10KB (indicates rich content)

---

## PENDING ITEM #4: Increase Hub Backend Startup Timeout
**Priority:** LOW  
**Category:** DevOps / Configuration  
**Effort:** 5 minutes  

### Description
start_all.ps1 reports "[WARN] Hub Backend :5000 did not respond on :5000 within 30s" even though the hub eventually starts. Need to increase timeout to account for LangGraph initialization + MCP pool startup.

### Current Code
```powershell
Write-Host "  Waiting for hub-backend (LangGraph + MCP init ~15s)..." -ForegroundColor Gray
Wait-Port 5000 "Hub Backend :5000" 30 | Out-Null
```

### Change To
```powershell
Write-Host "  Waiting for hub-backend (LangGraph + MCP init ~40-50s)..." -ForegroundColor Gray
Wait-Port 5000 "Hub Backend :5000" 60 | Out-Null
```

### Rationale
- Current timeout: 30s
- Actual startup time: ~40-50s
- Recommended timeout: 60s (2x safety margin)

### Files Involved
- `start_all.ps1` (line ~130)

### Acceptance Criteria
- ✅ No "[WARN]" message on normal startup
- ✅ Hub backend still waits appropriate time
- ✅ Script doesn't hang unnecessarily

---

## PENDING ITEM #5: Update Frontend Header to "DataHarmony-AI"
**Priority:** LOW  
**Category:** UI / Branding  
**Effort:** 10 minutes  

### Description
Hub frontend header still displays "Agentic AI Hub - Multi-Agent Enterprise System" instead of new branding "DataHarmony-AI - Enterprise CRUD Orchestration Platform".

### Current State
- README.md: ✅ Updated to "DataHarmony-AI"
- package.json files: ✅ Updated with new descriptions
- Browser titles (index.html): ✅ Updated
- Frontend component header: ❌ Still old name

### Fix Required
1. Locate the Header component (likely in `apps/hub-frontend/src/components/Header.tsx` or similar)
2. Find text:
   ```
   "Agentic AI Hub"
   "Multi-Agent Enterprise System"
   ```
3. Replace with:
   ```
   "DataHarmony-AI"
   "Enterprise CRUD Orchestration Platform"
   ```
4. Rebuild frontend:
   ```powershell
   cd apps\hub-frontend
   npm run dev
   ```
5. Verify browser shows new title

### Files to Search
- `apps/hub-frontend/src/components/Header.tsx`
- `apps/hub-frontend/src/components/HeaderTitle.tsx`
- `apps/hub-frontend/src/App.tsx`
- Any file containing "Agentic AI Hub" string

### Acceptance Criteria
- ✅ Header shows "DataHarmony-AI"
- ✅ Subtitle shows "Enterprise CRUD Orchestration Platform"
- ✅ Branding consistent across all frontends

---

## PENDING ITEM #6: Investigate Plan-Execute Timeline UI
**Priority:** MEDIUM  
**Category:** UI / Features  
**Effort:** 30 minutes  

### Description
Scenario 2 (multi-system query) completed successfully but PlanTimeline step visualization was not observed in the UI. Need to investigate whether:
1. Feature requires specific HUB_MODE (v6_planexec)
2. Frontend UI component not rendering
3. Backend not emitting step events correctly

### Investigation Steps
1. Check HUB_MODE in `apps/hub-backend/.env`
   - If not `v6_planexec`, switch to it and restart hub
2. Send multi-step request:
   ```
   "List all Workday employees and show me SAP materials with low stock"
   ```
3. Right panel should show "PlanTimeline" with:
   - Step 0: workday__list_employees (pending → running → done)
   - Step 1: sap__list_materials (pending → running → done)
   - Durations for each step

4. If still not visible:
   - Check browser console for errors
   - Verify backend is emitting `plan_step_start`, `plan_step_end` events
   - Check `PlanTimeline.tsx` component exists and is rendered

### Expected Output (v6_planexec+)
```
Right Panel: Activity | Events | Reports
  ├─ Step 0: workday__list_employees
  │  └─ pending (50ms) → running (2400ms) → done ✓
  └─ Step 1: sap__list_materials
     └─ pending (50ms) → running (1800ms) → done ✓
```

### Files to Check
- `apps/hub-backend/.env` (HUB_MODE setting)
- `apps/hub-backend/graph/nodes/plan_executor.py` (or similar)
- `apps/hub-frontend/src/components/PlanTimeline.tsx`
- `apps/hub-frontend/src/hooks/useEventStream.ts`

### Acceptance Criteria
- ✅ PlanTimeline renders with step pills
- ✅ Each pill shows pending → running → done transition
- ✅ Durations displayed accurately
- ✅ Works with HUB_MODE=v6_planexec (or v6 if synthesis auto-includes)

---

## PENDING ITEM #7: Test Enterprise Frontend Live-Polling Updates
**Priority:** MEDIUM  
**Category:** Testing / Integration  
**Effort:** 20 minutes  

### Description
Enterprise frontends (Salesforce, SAP, Workday, Jira UIs) should show live 3-second polling updates when AI writes data to systems. Need to verify that write operations appear immediately in corresponding UIs.

### Test Procedure
1. Open 2 browser windows side-by-side:
   - Left: Hub Dashboard (http://localhost:3000)
   - Right: Salesforce Frontend (http://localhost:3001)
2. In Salesforce Frontend, note current Accounts list
3. In Hub Dashboard, send:
   ```
   "Create a new Salesforce account for TechCorp with $5M revenue"
   ```
4. Watch Salesforce Frontend right side:
   - Within 3-5 seconds, new account should appear
   - Live-polling refresh should trigger
   - New row shows: Name=TechCorp, Revenue=$5M

5. Repeat for other systems:
   - SAP: Create material
   - Workday: Add employee
   - Jira: Create issue

### Files Involved
- `apps/salesforce-frontend/src/pages/Accounts.tsx`
- `apps/sap-frontend/src/pages/Materials.tsx`
- `apps/workday-frontend/src/pages/Employees.tsx`
- `apps/jira-frontend/src/pages/Issues.tsx`

### Acceptance Criteria
- ✅ New data appears in UI within 3-5s of write
- ✅ Live-polling refresh visible (data grid updates)
- ✅ No errors in frontend console
- ✅ Data persistence confirmed (refresh page, data remains)

---

## PENDING ITEM #8: Document HUB_MODE Rollout Sequence
**Priority:** LOW  
**Category:** Documentation  
**Effort:** 10 minutes  

### Description
Create a clear runbook showing how to safely test each feature by progressing through HUB_MODEs. Currently documented in README but not with step-by-step testing instructions.

### Deliverable
Add to README.md or create `TESTING_GUIDE.md`:
```markdown
# Testing Guide — HUB_MODE Progression

## Mode 1: legacy
- Test basic read reports
- No persistence, no writes
- Expected: Simple tri-agent pipeline

## Mode 2: v6_memory  
- Test multi-turn conversations
- Test persistence on browser reload
- Expected: ConversationList sidebar populated

## Mode 3: v6_hitl
- Test write approvals
- Test HITL flow (Approve/Reject/Modify)
- Expected: ApprovalCard appears before write executes

## Mode 4: v6_planexec
- Test plan-and-execute
- Test step-by-step timeline
- Expected: PlanTimeline shows step execution

## Mode 5: v6_synthesis
- Test cross-system synthesis
- Test risk analysis
- Expected: "Cross-System Insights" in PDF

## Mode 6: v6
- Full supervisor + 5 workers
- Full feature set
- Expected: NodeTracker shows supervisor→worker delegation
```

### Files Involved
- `README.md` (update HUB_MODE section)
- Create new `TESTING_GUIDE.md`

### Acceptance Criteria
- ✅ Clear step-by-step progression
- ✅ Expected outcomes documented for each mode
- ✅ Files to modify for each transition listed

---

## Summary Table

| # | Item | Priority | Status | Est. Time | Blocker |
|---|------|----------|--------|-----------|---------|
| 1 | Enable HITL Write Testing | HIGH | Not Started | 15m | Scenarios 3 |
| 2 | Test Multi-Turn Memory | MEDIUM | Not Started | 10m | Confidence |
| 3 | Verify Synthesis Output | MEDIUM | Not Started | 15m | Feature Validation |
| 4 | Increase Hub Timeout | LOW | Not Started | 5m | UX Polish |
| 5 | Update Frontend Branding | LOW | Not Started | 10m | Branding |
| 6 | Investigate Timeline UI | MEDIUM | Not Started | 30m | Feature Validation |
| 7 | Test Live-Polling Updates | MEDIUM | Not Started | 20m | Integration Test |
| 8 | Document Testing Guide | LOW | Not Started | 10m | Documentation |

**Total Estimated Effort:** ~115 minutes (1.9 hours)

---

## Implementation Notes

### Quick Start: Run All Tests
```powershell
# 1. Set HUB_MODE to v6_hitl
# Edit apps/hub-backend/.env, then:

# 2. Run Pending Items in order:
#    #1  - HITL testing (15m)
#    #2  - Memory testing (10m)
#    #6  - Timeline investigation (30m)
#    #7  - Live-polling tests (20m)
#    
#    Skip: #3, #4, #5, #8 (lower priority)

# Total: 75 minutes for full validation
```

### Configuration Checkpoints
- [ ] HUB_MODE set to v6_hitl
- [ ] Checkpointer connected ✅ (confirmed)
- [ ] All MCP servers online ✅ (32/32 tools confirmed)
- [ ] Database ready ✅ (5433 confirmed)
- [ ] Frontends loaded ✅ (10 tabs opened)

### Rollback Plan
If any test fails:
```powershell
# Revert to last known-good state
HUB_MODE=v6  # Set this in .env
# Restart hub backend
# All scenarios 1-2 guaranteed to work with v6
```

---

**Document Generated:** 2026-07-28 14:35 UTC  
**Next Review:** After Items #1-3 completed

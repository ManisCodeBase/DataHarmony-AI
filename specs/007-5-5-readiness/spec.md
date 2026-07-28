# DataHarmony-AI — 5/5 Production Readiness Specification

**Spec ID:** 007-5-5-readiness  
**Status:** IN PROGRESS  
**Target Date:** 2026-07-28  
**Author:** System Validation  

---

## Executive Summary

DataHarmony-AI is currently at **2/5 readiness** (Scenarios 1-2 passing). This specification defines all requirements to achieve **5/5 production readiness**, validating all 5 real-time test scenarios and resolving minor configuration/UI issues.

**Current State:**
- ✅ Scenario 1 (Simple Read Report): PASSING
- ✅ Scenario 2 (Multi-System Query): PASSING
- ⚠️ Scenario 3 (HITL Write Approval): BLOCKED - Config
- ⚠️ Scenario 4 (Multi-Turn Memory): READY - Not tested
- ⚠️ Scenario 5 (Cross-System Synthesis): READY - Not tested

**Target State:**
- ✅ All 5 scenarios fully tested and passing
- ✅ All configuration issues resolved
- ✅ All UI/UX polish completed
- ✅ Documentation updated
- ✅ System certified 5/5 production-ready

---

## Requirements Summary

### Category 1: Feature Completeness (3 items)

#### REQ-001: HITL Write Approval Testing
**Priority:** HIGH  
**Type:** Feature Validation  
**Acceptance Criteria:**
- HUB_MODE set to v6_hitl
- Hub backend restarted with new mode
- Write request (create account) triggers ApprovalCard
- ApprovalCard shows diff preview
- Approve/Reject/Modify buttons functional
- 15-minute countdown timer displays
- Approval flow completes without errors

**Test Scenario:** Create Salesforce account via hub → ApprovalCard appears → User approves → Account created

**Files Involved:**
- apps/hub-backend/.env (HUB_MODE)
- apps/hub-backend/graph/approval_gate.py
- apps/hub-frontend/src/components/ApprovalCard.tsx

---

#### REQ-002: Multi-Turn Memory Validation
**Priority:** HIGH  
**Type:** Feature Validation  
**Acceptance Criteria:**
- Multi-turn conversation executes without errors
- Turn 2 correctly references Turn 1 context ("that" resolution)
- ConversationList sidebar shows turn count
- Browser reload restores full thread
- PostgreSQL checkpoint table contains all turns
- No LLM context loss between turns

**Test Scenario:** Turn 1: "Show SAP materials" → Turn 2: "Filter that to qty < 100" → Reload → Thread intact

**Files Involved:**
- apps/hub-backend/agents/plan_models.py (conversation state)
- apps/hub-backend/routers/chat.py (persistence layer)
- apps/hub-frontend/src/components/ConversationList.tsx
- PostgreSQL: hub.conversations, hub.langgraph_checkpoints

---

#### REQ-003: Cross-System Synthesis Validation
**Priority:** HIGH  
**Type:** Feature Validation  
**Acceptance Criteria:**
- Multi-system query generates synthesis section in PDF
- "Cross-System Insights" header present
- Correlation analysis showing linked data
- Risk flags correctly identified and highlighted
- PDF file size > 12KB (indicates rich content)
- Synthesis logic completes without errors

**Test Scenario:** Query: "Opportunities >$500K where rep has leave request" → PDF includes synthesis with risk flags

**Files Involved:**
- apps/hub-backend/agents/synthesis.py
- apps/hub-backend/report/markdown_builder.py
- apps/hub-backend/report/templates/synthesis_section.md.j2

---

### Category 2: Configuration Fixes (2 items)

#### REQ-004: Hub Backend Startup Timeout
**Priority:** LOW  
**Type:** DevOps / Configuration  
**Acceptance Criteria:**
- Hub backend initialization timeout increased to 60s
- No "[WARN]" message on normal startup
- Script feedback clear about expected init time
- Hub backend fully ready before continuing

**Change Location:** start_all.ps1 line ~130  
**Current:** `Wait-Port 5000 "Hub Backend :5000" 30`  
**Target:** `Wait-Port 5000 "Hub Backend :5000" 60`

**Files Involved:**
- start_all.ps1

---

#### REQ-005: Timeline UI Investigation & Fix
**Priority:** MEDIUM  
**Type:** Feature / UI  
**Acceptance Criteria:**
- PlanTimeline renders step-by-step execution
- Each step shows: pending → running → complete
- Duration displayed for each step
- Timeline visible for multi-step queries
- Works with HUB_MODE=v6_planexec or v6_synthesis+

**Verification:** Multi-system query shows timeline pills in right panel

**Files Involved:**
- apps/hub-frontend/src/components/PlanTimeline.tsx
- apps/hub-backend/routers/chat.py (event emission)
- apps/hub-backend/.env (HUB_MODE)

---

### Category 3: UI/UX Polish (2 items)

#### REQ-006: Frontend Header Branding
**Priority:** LOW  
**Type:** UI / Branding  
**Acceptance Criteria:**
- Hub frontend header displays "DataHarmony-AI"
- Subtitle reads "Enterprise CRUD Orchestration Platform"
- All 5 frontend titles updated to show new branding
- No hardcoded old names remain
- Consistent across all pages

**Current:** "Agentic AI Hub - Multi-Agent Enterprise System"  
**Target:** "DataHarmony-AI - Enterprise CRUD Orchestration Platform"

**Files Involved:**
- apps/hub-frontend/src/components/Header.tsx (or similar)
- All frontend HTML title tags (already done for index.html)

---

#### REQ-007: Live-Polling Data Updates Verification
**Priority:** MEDIUM  
**Type:** Integration / Testing  
**Acceptance Criteria:**
- Enterprise frontends (3001-3004) auto-refresh every 3s
- New data from hub write operations appears within 3-5s
- Live-polling visible in UI (no errors)
- Data persistence confirmed after refresh
- All 4 systems (SF, SAP, WD, Jira) tested

**Test Procedure:** Write from hub → data appears in enterprise UI within 3s

**Files Involved:**
- apps/salesforce-frontend/src/hooks/usePolling.ts
- apps/sap-frontend/src/hooks/usePolling.ts
- apps/workday-frontend/src/hooks/usePolling.ts
- apps/jira-frontend/src/hooks/usePolling.ts

---

### Category 4: Documentation (1 item)

#### REQ-008: Comprehensive Testing Guide
**Priority:** LOW  
**Type:** Documentation  
**Acceptance Criteria:**
- Step-by-step guide for each scenario (1-5)
- HUB_MODE progression documented
- Expected outputs clearly specified
- Troubleshooting section for common issues
- Quick reference for operations

**Deliverable:** specs/007-5-5-readiness/TESTING_GUIDE.md

**Files Involved:**
- specs/007-5-5-readiness/TESTING_GUIDE.md (new)
- Update README.md with reference to guide

---

## Readiness Criteria

| Level | Definition | Current | Target |
|-------|-----------|---------|--------|
| **1/5** | Core services running | ✅ | ✅ |
| **2/5** | Scenarios 1-2 passing (read ops) | ✅ | ✅ |
| **3/5** | Scenario 3 passing (write approvals) | ❌ | ✅ |
| **4/5** | Scenarios 4-5 passing (memory + synthesis) | ❌ | ✅ |
| **5/5** | All configs fixed + docs complete + live-polling verified | ❌ | ✅ |

**To reach 5/5:**
- ✅ Resolve REQ-001 (HITL)
- ✅ Resolve REQ-002 (Memory)
- ✅ Resolve REQ-003 (Synthesis)
- ✅ Resolve REQ-004 (Timeout)
- ✅ Resolve REQ-005 (Timeline)
- ✅ Resolve REQ-006 (Branding)
- ✅ Resolve REQ-007 (Live-Polling)
- ✅ Resolve REQ-008 (Documentation)

---

## System Architecture Context

**Current HUB_MODE:** v6 (Full supervisor + workers)

**Mode Changes Required:**
1. REQ-001: Change to v6_hitl for HITL approval gate
2. REQ-003: Change to v6_synthesis (or stay v6 if synthesis included)

**Rollback Strategy:**
- All changes reversible
- No database migrations required
- Just edit .env and restart hub-backend

---

## Success Metrics

| Metric | Target | Acceptance |
|--------|--------|-----------|
| Scenarios Passing | 5/5 | All 5 PASSING |
| MCP Tools Connected | 32/32 | All connected |
| Hub Startup Time | <50s | No warnings |
| Report Generation Time | <10s | Fast iteration |
| Browser Tab Count | 10 | All opening |
| Database Persistence | 100% | No data loss |
| Frontend Response Time | <1s | Immediate UI |
| PDF Quality | >5KB each | Rich content |

---

## Dependencies & Execution Order

```
REQ-001 (HITL Test)
  ├─ Requires: Hub backend restart
  ├─ Blocks: None
  └─ Duration: 15 minutes

REQ-002 (Memory Test)
  ├─ Requires: Infrastructure ready ✅
  ├─ Blocks: None
  └─ Duration: 10 minutes

REQ-003 (Synthesis Test)
  ├─ Requires: HUB_MODE investigation
  ├─ Blocks: REQ-008
  └─ Duration: 15 minutes

REQ-004 (Timeout Fix)
  ├─ Requires: start_all.ps1 edit
  ├─ Blocks: None
  └─ Duration: 5 minutes

REQ-005 (Timeline Fix)
  ├─ Requires: Investigation
  ├─ Blocks: None
  └─ Duration: 30 minutes

REQ-006 (Branding)
  ├─ Requires: Component search
  ├─ Blocks: None
  └─ Duration: 10 minutes

REQ-007 (Live-Polling)
  ├─ Requires: All backends ready ✅
  ├─ Blocks: None
  └─ Duration: 20 minutes

REQ-008 (Documentation)
  ├─ Requires: REQ-001, REQ-002, REQ-003 complete
  ├─ Blocks: None
  └─ Duration: 10 minutes

Total Execution Time: ~115 minutes (1.9 hours)
```

---

## Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|-----------|
| Hub restart fails | LOW | HIGH | Rollback HUB_MODE to v6 |
| Memory test fails | LOW | MEDIUM | Check PostgreSQL connectivity |
| Timeline UI not visible | MEDIUM | MEDIUM | Switch to v6_planexec mode |
| Branding missing files | LOW | LOW | Search codebase for hardcoded strings |
| Live-polling slow | LOW | MEDIUM | Check network latency, database performance |

---

## Approval & Sign-Off

**Specification Status:** READY FOR EXECUTION

**Next Step:** Execute plan.md implementation sequence

---

**Created:** 2026-07-28  
**Version:** 1.0  
**Status:** APPROVED FOR IMPLEMENTATION

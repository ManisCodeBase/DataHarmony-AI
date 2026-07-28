# Hub Frontend Reorganization — Wave 3+

**Date**: 2026-07-19  
**Scope**: Right-side panel, event handling, state management  
**Status**: ✅ TypeScript compiled, ready for manual testing

## Overview

The hub-frontend has been redesigned to be **more organized, manageable, and scalable** across Waves 3-6:

### Key Improvements

#### 1. **Right Panel Reorganization** — From cluttered stacking to tabbed interface

**Before**: All right-side components (NodeTracker, ObservabilityFeed, ReportArchive) stacked vertically, competing for space.

**After**: Three cleanly separated tabs in `RightPanel.tsx`:

| Tab | Contents | Auto-switches when |
|-----|----------|-------------------|
| **Activity** | NodeTracker + PlanTimeline (Wave 3) + Synthesis banner (Wave 4) | `plan_created` or `handoff_start` event |
| **Events** | ObservabilityFeed (50-entry SSE log) | N/A (manual or badge notification) |
| **Reports** | ReportArchive (paginated PDF list) | `report_ready` event fires |

Each tab has a **badge counter** (Events: # new SSE events since last viewed, Reports: # new reports). The activity tab auto-hides when badges are cleared on other tabs.

#### 2. **Collapsible Conversation Sidebar** (Wave 6 prep)

Dashboard now has a left sidebar toggle (button in header) for `ConversationList`. When closed, gives ChatPanel more horizontal space. Future: load/save conversation threads from database.

#### 3. **Event System Extended** — types for all waves

`events.ts` now defines all SSE event types for Waves 2-5:

- **Wave 2**: `ApprovalRequiredEvent` (HITL)
- **Wave 3**: `PlanCreatedEvent`, `PlanStepStartEvent/End`, `PlanReplannedEvent`, `PlanCompleteEvent`
- **Wave 4**: `SynthesisFindingsEvent`
- **Wave 5**: `HandoffStartEvent`, `HandoffEndEvent`

These are typed in both backend (main.py schema) and frontend (events.ts).

#### 4. **Unified State Management** — `useGraphEvents` hook

**Old**: Separate hooks for each feature (NodeTracker, PlanTimeline)  
**New**: Single `useGraphEvents` hook that:
- Listens to SSE stream
- Manages node history (8-entry max)
- Tracks plan state (created → step-start/end → complete)
- Tracks handoff tree (supervisor hands off to agents)
- Tracks approval requests (HITL)
- Updates synthesis summary
- Maintains badge counts + active tab state
- **Auto-switches** tabs on key events

State types live in `types/state.ts` (shared between hook + components):
- `PlanState` / `PlanStepState` / `StepStatus`
- `HandoffRecord` / `RightTab` (activity | events | reports)

#### 5. **Type Consolidation** — shared types

Moved local type definitions out of components:

| Type | Before | After |
|------|--------|-------|
| `PlanState`, `StepStatus` | PlanTimeline.tsx | types/state.ts |
| `HandoffRecord` | NodeTracker.tsx | types/state.ts |
| `*Event` (Wave 2-5) | scattered | types/events.ts |

Components now **import** from shared types — no duplication, easier refactoring.

#### 6. **Improved Chat Panel**

- Now accepts `threadId` prop (for conversation threading in Wave 6)
- Dark theme matching Dashboard
- Better empty state with example prompts
- Textarea auto-resizes (Shift+Enter for newline)
- More compact styling

#### 7. **Enhanced Health Status**

- Updated to show checkpointer status (PostgreSQL availability for memory modes)
- Dark theme styling
- Compact MCP server dots (hidden on mobile)
- Tool count color-coded (green when all connected, yellow when missing)

#### 8. **Plan Timeline Visualization** (Wave 3)

Component now accepts `planState` prop and renders:
- Goal statement
- Step-by-step execution with status pills (pending, running, success, failed)
- Progress bar (completed / total steps)
- Replan count badge
- Duration per step
- Error messages for failed steps

Auto-animates progress as step events arrive.

## File Changes

### New Files
- `src/components/RightPanel.tsx` — tabbed right sidebar
- `src/types/events.ts` — extended (Wave 2-5 event types)
- `src/types/state.ts` — extended (plan, handoff, synthesis types)

### Modified Files

| File | Changes |
|------|---------|
| `src/components/Dashboard.tsx` | Rewritten: left sidebar toggle, header with HUB_MODE badge, new layout |
| `src/components/ChatPanel.tsx` | Rewritten: dark theme, threadId prop, textarea auto-resize |
| `src/components/PlanTimeline.tsx` | Rewritten: imports types from state.ts, accepts planState prop, renders execution |
| `src/components/NodeTracker.tsx` | Updated: imports HandoffRecord from state.ts, re-exports for compat |
| `src/components/HealthStatus.tsx` | Updated: dark theme, checkpointer status, compact styling |
| `src/hooks/useGraphEvents.ts` | Rewritten: plan + handoff + approval + synthesis + badge logic |
| `src/api/chat.ts` | Updated: optional threadId parameter |
| `src/types/api.ts` | Updated: added CheckpointerStatus to HealthResponse |

## Type Safety

**TypeScript compilation**: ✅ **PASS** (no errors)

All components and hooks properly typed. Shared types prevent drift.

## Next Steps (Wave 6+)

1. **ConversationList** — Load/save threads from backend
2. **ApprovalCard** — Implement in Dashboard (currently stubbed)
3. **Thread persistence** — Save/restore conversation history
4. **Supervisor UI** — Visualize handoff tree with agent roles
5. **Synthesis dashboard** — Render cross-system correlations

## Testing Checklist

- [ ] Dev server runs (`npm run dev`)
- [ ] No console errors
- [ ] Activity tab shows graph events  
- [ ] Events tab shows 50-item SSE log
- [ ] Reports tab shows archived PDFs
- [ ] Badges increment on new events/reports
- [ ] Auto-switch to Activity on `plan_created`
- [ ] Plan timeline animates through steps
- [ ] Left sidebar toggle works
- [ ] HUB_MODE badge displays correctly
- [ ] Dark theme looks professional

## Performance Notes

- Observability feed: max 50 entries (configurable in hook)
- Node history: max 8 entries
- Plan steps: no limit (but UI scrolls if >12)
- Badge counts: capped at 99
- Tab switching: O(1) — just ref update + badge reset

---

**Ready for**: Manual QA, integration testing with backend, Wave 3+ feature validation

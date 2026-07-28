# Hub Frontend Layout Reorganization

## Before: Right-side Panels Stack Vertically

**Problem**: All content compressed vertically → user can't see plan + events + reports at once

```
Header
├─ ConvList (optional)
├─ ChatPanel (flex-1)
└─ Right Panel Stack (w-80)
   ├─ NodeTracker (small, compact)
   ├─ ObservabilityFeed (truncated)
   └─ ReportArchive (often hidden)
```

**UX Issues**:
- Vertical stacking wastes horizontal space
- Must scroll within right panel to see everything
- No feedback (badges) about new events/reports
- Plan visualization doesn't fit
- No way to focus on specific data (events vs reports)

## After: Tabbed Right Panel + Collapsible Sidebar

**Solution**: Organize right-side content into tabs → clean, scalable

```
Header (HUB_MODE badge, toggle ConvList button)
├─ ConvList (collapsible, w-40)
├─ ChatPanel (flex-1, full height, dark theme)
└─ RightPanel (w-80, tabbed)
   ├─ Activity Tab (+ PlanTimeline, NodeTracker, SynthesisBanner)
   ├─ Events Tab (+ ObservabilityFeed 50-item log)
   └─ Reports Tab (+ ReportArchive)
       (each with badge counter: Events#, Reports#)
```

**UX Benefits**:
- Chat gets full-height real estate
- Each tab independently scrollable
- User can focus: execution (Activity) vs debugging (Events) vs downloads (Reports)
- Badge notifications alert user to new data
- Auto-switch on key events (plan_created → Activity, report_ready → Reports)
- Scales elegantly to Wave 3-5 features

## Tab Auto-Switch Logic

| Event | Auto-Switch To | Reason |
|-------|---|---|
| `plan_created` | Activity | New plan to visualize |
| `handoff_start` | Activity | Important: supervisor handoff |
| `report_ready` | Reports | User wants to download |
| [any other] | (badge only) | Don't interrupt, just notify |

## State Architecture

**useGraphEvents** hook manages all right-panel state:

```typescript
{
  // Node tracking
  currentNode: string | null,
  nodeHistory: NodeState[],
  
  // Plan (Wave 3+)
  planState: PlanState | null,  // goal, steps[], replan_count, is_complete
  
  // Handoff (Wave 5+)
  handoffHistory: HandoffRecord[],
  handoffCount: number,
  
  // Approval (Wave 2+)
  pendingApproval: ApprovalRequiredEvent | null,
  
  // Synthesis (Wave 4+)
  synthesisSummary: SynthesisFindingsEvent | null,
  
  // Tab state
  activeTab: 'activity' | 'events' | 'reports',
  eventsBadge: number,
  reportsBadge: number,
  switchTab(tab: RightTab): void,
  
  // Observability
  observabilityFeed: ObservabilityEntry[],  // max 50
}
```

All components (Dashboard, RightPanel, ChatPanel) receive this state via props.

## File Organization

### New Files
- **RightPanel.tsx** (270+ lines): Tabbed interface, badge rendering, auto-switch
- **types/state.ts**: PlanState, HandoffRecord, StepStatus, RightTab

### Modified Files
| File | Key Changes |
|------|---|
| Dashboard.tsx | Left sidebar toggle, header HUB_MODE badge, new layout |
| ChatPanel.tsx | Dark theme, threadId prop, textarea auto-resize |
| PlanTimeline.tsx | Prop-driven (planState), visualizes execution progress |
| NodeTracker.tsx | Imports HandoffRecord from state.ts |
| HealthStatus.tsx | Dark theme, checkpointer status |
| useGraphEvents.ts | Full rewrite: plan + handoff + approval + synthesis logic |
| types/events.ts | Extended: ~25 SSE event types (Wave 2-5) |
| types/api.ts | Added CheckpointerStatus |
| api/chat.ts | Optional threadId parameter |

## Component Tree

```
<Dashboard>
  ├─ <Header> HUB_MODE badge, sidebar toggle
  ├─ <ConversationList> (collapsible)
  ├─ <ChatPanel> (flex-1)
  │  ├─ ApprovalCard (floats above when pending)
  │  └─ Message history
  └─ <RightPanel> (w-80)
     ├─ TabButtons: Activity | Events⊕ | Reports⊕
     ├─ Activity content:
     │  ├─ <SynthesisBanner> (Wave 4+)
     │  ├─ <PlanTimeline> (Wave 3+)
     │  └─ <NodeTracker>
     ├─ Events content:
     │  └─ <ObservabilityFeed>
     └─ Reports content:
        └─ <ReportArchive>
```

## Type Safety

**TypeScript**: ✅ **0 errors**

All components properly typed. Shared types in types/state.ts prevent drift.

## Performance Tuning

- Observability feed: max 50 entries
- Node history: max 8 entries
- Badge counts: capped at 99
- Tab switching: O(1) ref update + badge reset
- No re-renders during SSE streaming (proper hook isolation)

## Testing Checklist

- [ ] Dev server runs (`npm run dev`)
- [ ] No console errors
- [ ] Activity tab shows graph events + plan timeline
- [ ] Events tab shows 50-item SSE log
- [ ] Reports tab shows archived PDFs
- [ ] Badges increment on new events/reports
- [ ] Auto-switch to Activity on `plan_created`
- [ ] Auto-switch to Reports on `report_ready`
- [ ] Left sidebar toggle works
- [ ] HUB_MODE badge displays (v6_memory, v6_hitl, etc.)
- [ ] Dark theme consistent
- [ ] Plan timeline animates through steps
- [ ] Synthesis banner renders (Wave 4+)
- [ ] ApprovalCard shows for HITL (Wave 2+)

---

**Status**: ✅ TypeScript compiled, ready for manual testing with `npm run dev`

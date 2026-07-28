import { useState, useCallback, useRef } from 'react';
import {
  SSEEvent, NodeEndEvent, NodeStartEvent,
  PlanCreatedEvent, PlanStepStartEvent, PlanStepEndEvent, PlanCompleteEvent,
  HandoffStartEvent, HandoffEndEvent,
  ApprovalRequiredEvent, SynthesisFindingsEvent,
} from '../types/events';
import {
  NodeState, ObservabilityEntry, PlanState, HandoffRecord, StepStatus,
} from '../types/state';
import { useSSE } from './useSSE';

const MAX_OBS_ENTRIES = 50;
const MAX_NODE_HISTORY = 8;

// Monotonic counter for unique observability entry IDs.
// Avoids duplicate-key warnings when same-type events arrive within the same ms.
let _obsSeq = 0;
export type RightTab = 'activity' | 'events' | 'reports';

export function useGraphEvents() {
  const [currentNode, setCurrentNode] = useState<string | null>(null);
  const [nodeHistory, setNodeHistory] = useState<NodeState[]>([]);
  const [observabilityFeed, setObservabilityFeed] = useState<ObservabilityEntry[]>([]);

  const [planState, setPlanState] = useState<PlanState | null>(null);
  const [handoffHistory, setHandoffHistory] = useState<HandoffRecord[]>([]);
  const [handoffCount, setHandoffCount] = useState(0);
  const [pendingApproval, setPendingApproval] = useState<ApprovalRequiredEvent | null>(null);
  const [synthesisSummary, setSynthesisSummary] = useState<SynthesisFindingsEvent | null>(null);

  const [eventsBadge, setEventsBadge] = useState(0);
  const [reportsBadge, setReportsBadge] = useState(0);
  const [activeTab, setActiveTab] = useState<RightTab>('activity');
  const activeTabRef = useRef<RightTab>('activity');

  const switchTab = useCallback((tab: RightTab) => {
    setActiveTab(tab);
    activeTabRef.current = tab;
    if (tab === 'events') setEventsBadge(0);
    if (tab === 'reports') setReportsBadge(0);
  }, []);

  const handleEvent = useCallback((event: SSEEvent) => {
    // Node tracking
    if (event.type === 'node_start') {
      setCurrentNode((event as NodeStartEvent).node);
    }
    if (event.type === 'node_end') {
      const e = event as NodeEndEvent;
      setCurrentNode(null);
      setNodeHistory((prev) => [
        { name: e.node, status: 'completed' as const, endedAt: e.timestamp, durationMs: e.duration_ms },
        ...prev,
      ].slice(0, MAX_NODE_HISTORY));
    }

    // Plan-and-execute (Wave 3)
    if (event.type === 'plan_created') {
      const e = event as PlanCreatedEvent;
      setPlanState({
        goal: e.goal,
        steps: e.steps.map((s) => ({
          step: { index: s.index, tool_name: s.tool_name, system: s.system,
                  operation: s.operation as 'read' | 'create' | 'update' | 'delete',
                  reasoning: s.reasoning },
          status: 'pending' as StepStatus,
        })),
        replan_count: 0, is_complete: false,
        total_steps: e.steps.length, successful_steps: 0,
      });
      if (activeTabRef.current !== 'activity') switchTab('activity');
    }
    if (event.type === 'plan_step_start') {
      const e = event as PlanStepStartEvent;
      setPlanState((prev) => prev ? {
        ...prev, steps: prev.steps.map((s) =>
          s.step.index === e.step_index ? { ...s, status: 'running' as StepStatus } : s
        ),
      } : prev);
    }
    if (event.type === 'plan_step_end') {
      const e = event as PlanStepEndEvent;
      setPlanState((prev) => prev ? {
        ...prev, steps: prev.steps.map((s) =>
          s.step.index === e.step_index
            ? { ...s, status: (e.success ? 'success' : 'failed') as StepStatus,
                duration_ms: e.duration_ms, error: e.error_message }
            : s
        ),
      } : prev);
    }
    if (event.type === 'plan_replanned') {
      setPlanState((prev) => prev ? {
        ...prev, replan_count: prev.replan_count + 1,
        steps: prev.steps.map((s) => ({ ...s, status: 'pending' as StepStatus })),
      } : prev);
    }
    if (event.type === 'plan_complete') {
      const e = event as PlanCompleteEvent;
      setPlanState((prev) => prev ? {
        ...prev, is_complete: true,
        total_steps: e.total_steps, successful_steps: e.successful_steps,
      } : prev);
    }

    // Supervisor handoffs (Wave 5)
    if (event.type === 'handoff_start') {
      const e = event as HandoffStartEvent;
      setHandoffCount((c) => c + 1);
      setHandoffHistory((prev) => [...prev, {
        from_agent: e.from_agent, to_agent: e.to_agent,
        sub_question: e.sub_question, started_at: e.timestamp,
      }]);
      if (activeTabRef.current !== 'activity') switchTab('activity');
    }
    if (event.type === 'handoff_end') {
      const e = event as HandoffEndEvent;
      setHandoffHistory((prev) => prev.map((h) =>
        h.to_agent === e.to_agent && !h.ended_at
          ? { ...h, ended_at: e.timestamp, success: e.success, result_summary: e.result_summary }
          : h
      ));
    }

    // HITL approval (Wave 2)
    if (event.type === 'approval_required') {
      setPendingApproval(event as ApprovalRequiredEvent);
    }

    // Synthesis (Wave 4)
    if (event.type === 'synthesis_findings') {
      setSynthesisSummary(event as SynthesisFindingsEvent);
    }

    // Report ready badge
    if (event.type === 'report_ready' && activeTabRef.current !== 'reports') {
      setReportsBadge((c) => c + 1);
      // Auto-switch to reports when a new report arrives
      switchTab('reports');
    }

    // Observability feed
    setObservabilityFeed((prev) => {
      const ts = event.timestamp ?? new Date().toISOString();
      const next = [
        { id: `obs-${++_obsSeq}`, event, timestamp: ts },
        ...prev,
      ].slice(0, MAX_OBS_ENTRIES);
      if (activeTabRef.current !== 'events') {
        setEventsBadge((c) => Math.min(c + 1, 99));
      }
      return next;
    });
  }, [switchTab]);

  useSSE('/api/graph/events', handleEvent);

  return {
    currentNode, nodeHistory, observabilityFeed,
    planState, handoffHistory, handoffCount,
    pendingApproval, clearApproval: useCallback(() => setPendingApproval(null), []),
    synthesisSummary,
    eventsBadge, reportsBadge,
    activeTab, switchTab,
    clearPlan: useCallback(() => {
      setPlanState(null);
      setHandoffHistory([]);
      setHandoffCount(0);
      setSynthesisSummary(null);
    }, []),
  };
}

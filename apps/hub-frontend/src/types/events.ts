export type SSEEventType =
  | 'node_start'
  | 'node_end'
  | 'tool_call'
  | 'tool_result'
  | 'tool_error'
  | 'agent_message'
  | 'clarification_needed'
  | 'mcp_warning'
  | 'report_ready'
  | 'error'
  // Wave 2 — HITL
  | 'approval_required'
  // Wave 3 — Plan-and-Execute
  | 'plan_created'
  | 'plan_step_start'
  | 'plan_step_end'
  | 'plan_replanned'
  | 'plan_complete'
  // Wave 4 — Synthesis
  | 'synthesis_findings'
  // Wave 5 — Supervisor
  | 'handoff_start'
  | 'handoff_end';

export interface BaseSSEEvent {
  type: SSEEventType;
  timestamp: string;
}

export interface NodeStartEvent extends BaseSSEEvent {
  type: 'node_start';
  node: string;
  thread_id?: string;
}

export interface NodeEndEvent extends BaseSSEEvent {
  type: 'node_end';
  node: string;
  duration_ms: number;
}

export interface ToolCallEvent extends BaseSSEEvent {
  type: 'tool_call';
  tool: string;
  system: string;
  args: Record<string, unknown>;
}

export interface ToolResultEvent extends BaseSSEEvent {
  type: 'tool_result';
  tool: string;
  success: boolean;
  duration_ms: number;
}

export interface ToolErrorEvent extends BaseSSEEvent {
  type: 'tool_error';
  tool: string;
  error: string;
}

export interface AgentMessageEvent extends BaseSSEEvent {
  type: 'agent_message';
  agent: string;
  content: string;
  report_id?: string;
  download_url?: string;
}

export interface ClarificationNeededEvent extends BaseSSEEvent {
  type: 'clarification_needed';
  question: string;
}

// Wave 2 — HITL
export interface ApprovalRequiredEvent extends BaseSSEEvent {
  type: 'approval_required';
  thread_id: string;
  checkpoint_id: string;
  tool_name: string;
  system: 'salesforce' | 'sap' | 'workday' | 'jira' | 'local';
  operation: 'create' | 'update' | 'delete';
  tool_args: Record<string, unknown>;
  diff_preview: { before: Record<string, unknown> | null; after: Record<string, unknown> } | null;
  human_summary: string;
  proposed_at: string;
  expires_at: string;
}

// Wave 3 — Plan-and-Execute
export interface PlanCreatedEvent extends BaseSSEEvent {
  type: 'plan_created';
  goal: string;
  steps: Array<{
    index: number;
    tool_name: string;
    system: string;
    operation: string;
    reasoning: string;
  }>;
}

export interface PlanStepStartEvent extends BaseSSEEvent {
  type: 'plan_step_start';
  step_index: number;
  tool_name: string;
  resolved_args: Record<string, unknown>;
}

export interface PlanStepEndEvent extends BaseSSEEvent {
  type: 'plan_step_end';
  step_index: number;
  tool_name: string;
  success: boolean;
  result_preview?: string;
  error_message?: string;
  duration_ms?: number;
}

export interface PlanReplannedEvent extends BaseSSEEvent {
  type: 'plan_replanned';
  reason: string;
  old_step_count: number;
  new_step_count: number;
}

export interface PlanCompleteEvent extends BaseSSEEvent {
  type: 'plan_complete';
  total_steps: number;
  successful_steps: number;
}

// Wave 4 — Synthesis
export interface SynthesisFindingsEvent extends BaseSSEEvent {
  type: 'synthesis_findings';
  skipped?: boolean;
  correlation_count: number;
  anomaly_count: number;
  risk_flag_count: number;
  recommendation_count?: number;
}

// Wave 5 — Supervisor
export interface HandoffStartEvent extends BaseSSEEvent {
  type: 'handoff_start';
  from_agent: string;
  to_agent: string;
  sub_question: string;
}

export interface HandoffEndEvent extends BaseSSEEvent {
  type: 'handoff_end';
  from_agent: string;
  to_agent: string;
  success: boolean;
  result_summary?: string;
}

export interface MCPWarningEvent extends BaseSSEEvent {
  type: 'mcp_warning';
  system: string;
  message: string;
}

export interface ReportReadyEvent extends BaseSSEEvent {
  type: 'report_ready';
  report_id: string;
  download_url: string;
}

export interface ErrorEvent extends BaseSSEEvent {
  type: 'error';
  message: string;
}

export type SSEEvent =
  | NodeStartEvent
  | NodeEndEvent
  | ToolCallEvent
  | ToolResultEvent
  | ToolErrorEvent
  | AgentMessageEvent
  | ClarificationNeededEvent
  | MCPWarningEvent
  | ReportReadyEvent
  | ErrorEvent
  | ApprovalRequiredEvent
  | PlanCreatedEvent
  | PlanStepStartEvent
  | PlanStepEndEvent
  | PlanReplannedEvent
  | PlanCompleteEvent
  | SynthesisFindingsEvent
  | HandoffStartEvent
  | HandoffEndEvent
  | BaseSSEEvent;

import { SSEEvent } from './events';

export type NodeStatus = 'pending' | 'running' | 'completed' | 'failed';

export interface NodeState {
  name: string;
  status: NodeStatus;
  startedAt?: string;
  endedAt?: string;
  durationMs?: number;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  downloadUrl?: string;
  reportId?: string;
  isLoading?: boolean;
}

export interface ObservabilityEntry {
  id: string;
  event: SSEEvent;
  timestamp: string;
}

// Plan-and-Execute types (Wave 3)
export type StepStatus = 'pending' | 'running' | 'success' | 'failed' | 'skipped';

export interface PlanStepDef {
  index: number;
  tool_name: string;
  system: string;
  operation: 'read' | 'create' | 'update' | 'delete';
  reasoning: string;
}

export interface PlanStepState {
  step: PlanStepDef;
  status: StepStatus;
  duration_ms?: number;
  error?: string;
}

export interface PlanState {
  goal: string;
  steps: PlanStepState[];
  replan_count: number;
  is_complete: boolean;
  total_steps: number;
  successful_steps: number;
}

// Supervisor handoff types (Wave 5)
export interface HandoffRecord {
  from_agent: string;
  to_agent: string;
  sub_question: string;
  started_at: string;
  ended_at?: string | null;
  result_summary?: string | null;
  success?: boolean | null;
}

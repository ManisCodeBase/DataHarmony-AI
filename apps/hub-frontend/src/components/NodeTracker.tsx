import { CheckCircle, Circle, Loader2, GitBranch, ArrowRight } from 'lucide-react';
import { NodeState, HandoffRecord } from '../types/state';

// Re-export HandoffRecord so callers that imported it from here still work
export type { HandoffRecord };

// ── Props ────────────────────────────────────────────────────────────────────

interface NodeTrackerProps {
  currentNode: string | null;
  nodeHistory: NodeState[];
  handoffHistory?: HandoffRecord[];
  handoffCount?: number;
  maxHandoffs?: number;
}

// ── Constants ────────────────────────────────────────────────────────────────

const NODE_LABELS: Record<string, string> = {
  ingest:          'Ingest & Classify',
  data_gathering:  'Data Gathering',
  tool_extractor:  'Tool Output Extraction',
  analysis:        'Analysis & Validation',
  synthesis:       'Cross-System Synthesis',
  report_compiler: 'Report Compiler',
  clarification:   'Clarification',
  error_summary:   'Error Summary',
  supervisor:      'Supervisor',
  planner:         'Planner',
  executor:        'Executor',
  observer:        'Observer',
};

const WORKER_LABELS: Record<string, string> = {
  salesforce_agent: 'Salesforce CRM',
  sap_agent:        'SAP ERP',
  workday_agent:    'Workday HRM',
  jira_agent:       'Jira PM',
  local_agent:      'Local Data',
};

const WORKER_COLORS: Record<string, string> = {
  salesforce_agent: 'bg-blue-600',
  sap_agent:        'bg-amber-600',
  workday_agent:    'bg-green-600',
  jira_agent:       'bg-indigo-600',
  local_agent:      'bg-gray-600',
};

// ── HandoffTree sub-component ─────────────────────────────────────────────────

function HandoffTree({
  handoffs,
  count,
  max,
}: Readonly<{ handoffs: HandoffRecord[]; count: number; max: number }>) {
  if (handoffs.length === 0) return null;

  return (
    <div className="mt-3">
      <div className="flex items-center justify-between mb-2">
        <p className="text-xs text-gray-400 flex items-center gap-1">
          <GitBranch className="w-3 h-3" /> Handoffs
        </p>
        <span className={`text-xs font-mono ${count >= max ? 'text-orange-400' : 'text-gray-500'}`}>
          {count}/{max}
        </span>
      </div>
      <div className="space-y-1.5">
        {handoffs.map((h, i) => {
          const workerColor = WORKER_COLORS[h.to_agent] ?? 'bg-gray-600';
          const workerLabel = WORKER_LABELS[h.to_agent] ?? h.to_agent;
          const isDone = h.ended_at != null;
          const failed = isDone && h.success === false;
          const borderClass = failed
            ? 'border-red-800 bg-red-950/30'
            : isDone
            ? 'border-gray-700 bg-gray-800/40'
            : 'border-blue-700/50 bg-blue-950/20';
          const dotClass = !isDone
            ? 'animate-pulse bg-blue-400'
            : failed
            ? 'bg-red-500'
            : 'bg-emerald-500';
          const handoffKey = `${h.to_agent}-${h.started_at}-${i}`;
          return (
            <div key={handoffKey} className={`rounded-lg border px-2.5 py-2 text-xs ${borderClass}`}>
              {/* Header row */}
              <div className="flex items-center gap-1.5 mb-1">
                <span className={`w-2 h-2 rounded-full flex-shrink-0 ${dotClass}`} />
                <span className={`text-xs font-semibold px-1.5 py-0 rounded ${workerColor} text-white`}>
                  {workerLabel}
                </span>
                {isDone && (
                  <span className={`ml-auto text-xs ${
                    failed ? 'text-red-400' : 'text-emerald-400'
                  }`}>
                    {failed ? '✕ Failed' : '✓ Done'}
                  </span>
                )}
                {!isDone && (
                  <Loader2 className="w-3 h-3 text-blue-400 animate-spin ml-auto" />
                )}
              </div>
              {/* Sub-question */}
              <p className="text-gray-400 truncate" title={h.sub_question}>
                <ArrowRight className="w-3 h-3 inline-block mr-0.5 text-gray-600" />
                {h.sub_question}
              </p>
              {/* Result summary */}
              {h.result_summary && (
                <p className="text-gray-500 mt-0.5 truncate text-[10px]" title={h.result_summary}>
                  {h.result_summary}
                </p>
              )}
            </div>
          );
        })}
        {count >= max && (
          <p className="text-xs text-orange-400 px-1">
            ⚠ Handoff cap ({max}) reached
          </p>
        )}
      </div>
    </div>
  );
}

// ── Main NodeTracker component ────────────────────────────────────────────────

export function NodeTracker({
  currentNode,
  nodeHistory,
  handoffHistory = [],
  handoffCount = 0,
  maxHandoffs = 8,
}: Readonly<NodeTrackerProps>) {
  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
      <h2 className="text-sm font-semibold text-gray-800 mb-3">Node Tracker</h2>

      {currentNode ? (
        <div className="flex items-center gap-2 mb-3 bg-blue-50 rounded-lg px-3 py-2">
          <Loader2 className="w-4 h-4 text-blue-500 animate-spin flex-shrink-0" />
          <div>
            <p className="text-xs font-medium text-blue-700">Running</p>
            <p className="text-sm text-blue-900">{NODE_LABELS[currentNode] ?? currentNode}</p>
          </div>
        </div>
      ) : (
        <div className="flex items-center gap-2 mb-3 bg-gray-50 rounded-lg px-3 py-2">
          <Circle className="w-4 h-4 text-gray-400 flex-shrink-0" />
          <p className="text-sm text-gray-400">Idle</p>
        </div>
      )}

      {nodeHistory.length > 0 && (
        <>
          <p className="text-xs text-gray-400 mb-2">Recent ({nodeHistory.length})</p>
          <div className="space-y-1">
            {nodeHistory.map((node, idx) => {
              const nodeKey = `${node.name}-${idx}`;
              return (
                <div
                  key={nodeKey}
                  className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-gray-50"
                >
                  <CheckCircle className="w-3.5 h-3.5 text-green-500 flex-shrink-0" />
                  <div className="flex-1 min-w-0">
                    <p className="text-xs text-gray-700 truncate">
                      {NODE_LABELS[node.name] ?? node.name}
                    </p>
                  </div>
                  {node.durationMs != null && (
                    <span className="text-xs text-gray-400 flex-shrink-0">
                      {node.durationMs < 1000
                        ? `${Math.round(node.durationMs)}ms`
                        : `${(node.durationMs / 1000).toFixed(1)}s`}
                    </span>
                  )}
                </div>
              );
            })}
          </div>
        </>
      )}

      {/* Supervisor→Worker handoff tree — only shown in v6 mode when handoffs exist */}
      <HandoffTree handoffs={handoffHistory} count={handoffCount} max={maxHandoffs} />
    </div>
  );
}

/**
 * PlanTimeline — live plan step progress component.
 *
 * Driven by PlanState from useGraphEvents (which consumes plan_* SSE events).
 * Pass the planState prop from Dashboard — no internal event handling needed.
 *
 * Task: T308 (Wave 3 — Plan-and-Execute)
 */

import { PlanState, StepStatus } from '../types/state';

// Re-export so existing callers that imported from here still work
export type { PlanState, StepStatus };

// ── Status styling ────────────────────────────────────────────────────────────

const STATUS_CONFIG: Record<StepStatus, { color: string; icon: string; label: string }> = {
  pending:  { color: "bg-gray-700 text-gray-400",                          icon: "○", label: "Pending"  },
  running:  { color: "bg-blue-600 text-white animate-pulse",               icon: "●", label: "Running"  },
  success:  { color: "bg-emerald-600 text-white",                          icon: "✓", label: "Done"     },
  failed:   { color: "bg-red-600 text-white",                              icon: "✕", label: "Failed"   },
  skipped:  { color: "bg-gray-600 text-gray-300 opacity-60",               icon: "–", label: "Skipped"  },
};

const OP_BADGE: Record<string, string> = {
  read:   "bg-blue-900/50 text-blue-300 border border-blue-700",
  create: "bg-emerald-900/50 text-emerald-300 border border-emerald-700",
  update: "bg-yellow-900/50 text-yellow-300 border border-yellow-700",
  delete: "bg-red-900/50 text-red-300 border border-red-700",
};

// ── PlanTimeline component ────────────────────────────────────────────────────

interface Props {
  plan: PlanState | null;
}

export function PlanTimeline({ plan }: Readonly<Props>) {
  if (!plan) return null;

  const successCount = plan.steps.filter((s) => s.status === "success").length;
  const totalCount = plan.steps.length;
  const progress = totalCount > 0 ? (successCount / totalCount) * 100 : 0;

  return (
    <div className="rounded-lg border border-gray-700 bg-gray-900 overflow-hidden text-sm">
      {/* Header */}
      <div className="px-3 py-2 bg-gray-800 border-b border-gray-700 flex items-center justify-between gap-3">
        <div className="flex-1 min-w-0">
          <p className="text-xs text-gray-400 font-medium uppercase tracking-wide mb-0.5">Execution Plan</p>
          <p className="text-white text-xs truncate" title={plan.goal}>{plan.goal}</p>
        </div>
        <div className="flex-shrink-0 text-xs text-gray-400 whitespace-nowrap">
          {successCount}/{totalCount}
          {plan.replan_count > 0 && (
            <span className="ml-2 px-1.5 py-0.5 rounded bg-yellow-800 text-yellow-200 text-xs">
              ×{plan.replan_count} replan
            </span>
          )}
        </div>
      </div>

      {/* Progress bar */}
      <div className="h-0.5 bg-gray-800">
        <div
          className="h-full bg-emerald-500 transition-all duration-500"
          style={{ width: `${progress}%` }}
        />
      </div>

      {/* Steps */}
      <div className="divide-y divide-gray-800 max-h-48 overflow-y-auto">
        {plan.steps.map(({ step, status, duration_ms, error }) => {
          const cfg = STATUS_CONFIG[status];
          const stepKey = `${step.index}-${step.tool_name}`;
          return (
            <div
              key={stepKey}
              className={`flex items-start gap-2 px-3 py-2 transition-colors text-xs ${
                status === "running" ? "bg-gray-800/60" : ""
              }`}
            >
              <span
                className={`flex-shrink-0 w-5 h-5 rounded-full flex items-center justify-center text-xs font-bold mt-0.5 ${cfg.color}`}
                title={cfg.label}
              >
                {cfg.icon}
              </span>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-1 flex-wrap">
                  <span className="font-mono text-gray-200 truncate">{step.tool_name}</span>
                  <span className={`text-xs px-1 rounded ${OP_BADGE[step.operation] ?? "bg-gray-700 text-gray-300"}`}>
                    {step.operation}
                  </span>
                </div>
                {error && (
                  <p className="text-red-400 mt-0.5 truncate" title={error}>⚠ {error}</p>
                )}
              </div>
              {duration_ms !== undefined && duration_ms > 0 && (
                <span className="flex-shrink-0 text-gray-500 tabular-nums">
                  {duration_ms < 1000 ? `${Math.round(duration_ms)}ms` : `${(duration_ms / 1000).toFixed(1)}s`}
                </span>
              )}
            </div>
          );
        })}
      </div>

      {/* Completion footer */}
      {plan.is_complete && (
        <div className="px-3 py-1.5 bg-gray-800 border-t border-gray-700 text-xs text-gray-400">
          {plan.successful_steps === plan.total_steps
            ? `✓ All ${plan.total_steps} steps completed`
            : `${plan.successful_steps}/${plan.total_steps} steps succeeded`}
        </div>
      )}
    </div>
  );
}

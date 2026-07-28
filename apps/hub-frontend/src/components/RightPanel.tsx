/**
 * RightPanel — tabbed right-side panel for the Hub Dashboard.
 *
 * Three tabs:
 *   Activity   — NodeTracker (graph nodes + supervisor handoff tree) + PlanTimeline
 *   Events     — ObservabilityFeed (real-time SSE event log)
 *   Reports    — ReportArchive (PDF download list)
 *
 * Auto-switches:
 *   plan_created / handoff_start → Activity tab
 *   report_ready                 → Reports tab
 *
 * Badge counts show new-since-last-viewed events/reports.
 */

import { ReactNode } from 'react';
import { Activity, Radio, FileText } from 'lucide-react';
import { NodeTracker } from './NodeTracker';
import { ObservabilityFeed } from './ObservabilityFeed';
import { ReportArchive } from './ReportArchive';
import { PlanTimeline } from './PlanTimeline';
import { NodeState, PlanState, HandoffRecord, ObservabilityEntry } from '../types/state';
import { RightTab } from '../hooks/useGraphEvents';
import { SynthesisFindingsEvent } from '../types/events';

interface RightPanelProps {
  activeTab: RightTab;
  onTabChange: (tab: RightTab) => void;

  // Activity tab data
  currentNode: string | null;
  nodeHistory: NodeState[];
  planState: PlanState | null;
  handoffHistory: HandoffRecord[];
  handoffCount: number;
  synthesisSummary: SynthesisFindingsEvent | null;

  // Events tab data
  observabilityFeed: ObservabilityEntry[];

  // Badge counts
  eventsBadge: number;
  reportsBadge: number;
}

// ── Tab button ────────────────────────────────────────────────────────────────

interface TabButtonProps {
  id: RightTab;
  label: string;
  icon: ReactNode;
  badge?: number;
  isActive: boolean;
  onClick: (id: RightTab) => void;
}

function TabButton({ id, label, icon, badge, isActive, onClick }: Readonly<TabButtonProps>) {
  return (
    <button
      onClick={() => onClick(id)}
      className={`
        relative flex items-center gap-1.5 px-3 py-2 text-xs font-medium rounded-t-lg
        transition-colors border-b-2 select-none
        ${isActive
          ? 'border-blue-500 text-blue-400 bg-gray-800'
          : 'border-transparent text-gray-500 hover:text-gray-300 hover:bg-gray-800/50'
        }
      `}
      aria-selected={isActive}
      role="tab"
    >
      {icon}
      <span>{label}</span>
      {badge && badge > 0 ? (
        <span className="absolute -top-1 -right-1 min-w-[16px] h-4 px-1 rounded-full
          bg-blue-500 text-white text-[10px] font-bold flex items-center justify-center">
          {badge > 99 ? '99+' : badge}
        </span>
      ) : null}
    </button>
  );
}

// ── Synthesis summary banner ──────────────────────────────────────────────────

function SynthesisBanner({ summary }: Readonly<{ summary: SynthesisFindingsEvent }>) {
  if (summary.skipped || (summary.correlation_count === 0 && summary.risk_flag_count === 0)) {
    return null;
  }
  return (
    <div className="mx-3 mb-2 px-3 py-2 rounded-lg bg-purple-900/40 border border-purple-700 text-xs text-purple-200">
      <p className="font-semibold mb-0.5">✦ Cross-System Synthesis</p>
      <div className="flex gap-3 text-purple-300">
        {summary.correlation_count > 0 && (
          <span>{summary.correlation_count} correlation{summary.correlation_count !== 1 ? 's' : ''}</span>
        )}
        {summary.risk_flag_count > 0 && (
          <span className="text-orange-300">⚠ {summary.risk_flag_count} risk flag{summary.risk_flag_count !== 1 ? 's' : ''}</span>
        )}
        {(summary.recommendation_count ?? 0) > 0 && (
          <span>{summary.recommendation_count} recommendation{summary.recommendation_count !== 1 ? 's' : ''}</span>
        )}
      </div>
    </div>
  );
}

// ── Main RightPanel ───────────────────────────────────────────────────────────

export function RightPanel({
  activeTab, onTabChange,
  currentNode, nodeHistory, planState, handoffHistory, handoffCount, synthesisSummary,
  observabilityFeed,
  eventsBadge, reportsBadge,
}: Readonly<RightPanelProps>) {
  return (
    <div className="flex flex-col h-full bg-gray-900 rounded-xl border border-gray-700 overflow-hidden">

      {/* Tab bar */}
      <div
        className="flex items-center gap-1 px-2 pt-2 border-b border-gray-700 bg-gray-900 flex-shrink-0"
        role="tablist"
        aria-label="Right panel tabs"
      >
        <TabButton
          id="activity"
          label="Activity"
          icon={<Activity className="w-3.5 h-3.5" />}
          isActive={activeTab === 'activity'}
          onClick={onTabChange}
        />
        <TabButton
          id="events"
          label="Events"
          icon={<Radio className="w-3.5 h-3.5" />}
          badge={eventsBadge}
          isActive={activeTab === 'events'}
          onClick={onTabChange}
        />
        <TabButton
          id="reports"
          label="Reports"
          icon={<FileText className="w-3.5 h-3.5" />}
          badge={reportsBadge}
          isActive={activeTab === 'reports'}
          onClick={onTabChange}
        />
      </div>

      {/* Tab content */}
      <div className="flex-1 overflow-hidden">

        {/* ── Activity tab ──────────────────────────────────────────────── */}
        {activeTab === 'activity' && (
          <div className="h-full flex flex-col overflow-y-auto p-3 gap-3">
            {/* Synthesis banner (when present) */}
            {synthesisSummary && <SynthesisBanner summary={synthesisSummary} />}

            {/* Plan timeline (when a plan is active) */}
            {planState && (
              <section>
                <PlanTimeline plan={planState} />
              </section>
            )}

            {/* Node tracker + handoff tree (always shown) */}
            <section className="flex-1">
              <NodeTracker
                currentNode={currentNode}
                nodeHistory={nodeHistory}
                handoffHistory={handoffHistory}
                handoffCount={handoffCount}
                maxHandoffs={8}
              />
            </section>

            {/* Empty state */}
            {!planState && !handoffHistory.length && !currentNode && nodeHistory.length === 0 && (
              <div className="flex-1 flex flex-col items-center justify-center text-gray-600 text-xs gap-2 py-8">
                <Activity className="w-8 h-8 opacity-30" />
                <p>Graph activity will appear here</p>
                <p className="text-gray-700">Send a message to start</p>
              </div>
            )}
          </div>
        )}

        {/* ── Events tab ────────────────────────────────────────────────── */}
        {activeTab === 'events' && (
          <div className="h-full overflow-hidden">
            <ObservabilityFeed entries={observabilityFeed} />
          </div>
        )}

        {/* ── Reports tab ───────────────────────────────────────────────── */}
        {activeTab === 'reports' && (
          <div className="h-full overflow-y-auto p-3">
            <ReportArchive />
          </div>
        )}

      </div>
    </div>
  );
}

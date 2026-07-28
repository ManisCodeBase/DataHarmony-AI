/**
 * Dashboard — top-level layout for the Agentic AI Hub.
 *
 * Layout:
 *   [Header: logo + HUB_MODE badge + health status]
 *   [ConvList (toggle)] [ChatPanel + PlanTimeline + ApprovalCard] [RightPanel tabs]
 *
 * Right panel (Activity | Events | Reports) is organized and collapsible
 * per tab. Auto-switches tab on key events.
 */

import { useState, useCallback } from 'react';
import { MessageSquare, PanelLeftOpen, PanelLeftClose, Zap } from 'lucide-react';
import { ChatPanel } from './ChatPanel';
import { RightPanel } from './RightPanel';
import { HealthStatus } from './HealthStatus';
import { ConversationList } from './ConversationList';
import { ApprovalCard } from './ApprovalCard';
import { useGraphEvents } from '../hooks/useGraphEvents';
import { useThread } from '../hooks/useThread';

const HUB_MODE = (import.meta.env.VITE_HUB_MODE as string) || '';

function HubModeBadge() {
  if (!HUB_MODE || HUB_MODE === 'legacy') return null;
  const colors: Record<string, string> = {
    v6_memory:    'bg-blue-900/50 text-blue-300 border-blue-700',
    v6_hitl:      'bg-yellow-900/50 text-yellow-300 border-yellow-700',
    v6_planexec:  'bg-purple-900/50 text-purple-300 border-purple-700',
    v6_synthesis: 'bg-pink-900/50 text-pink-300 border-pink-700',
    v6:           'bg-emerald-900/50 text-emerald-300 border-emerald-700',
  };
  const cls = colors[HUB_MODE] ?? 'bg-gray-700 text-gray-300 border-gray-600';
  return (
    <span className={`flex items-center gap-1 px-2 py-0.5 rounded text-xs font-mono border ${cls}`}>
      <Zap className="w-3 h-3" />
      {HUB_MODE}
    </span>
  );
}

export function Dashboard() {
  const {
    currentNode, nodeHistory, observabilityFeed,
    planState, handoffHistory, handoffCount, synthesisSummary,
    pendingApproval, clearApproval,
    eventsBadge, reportsBadge,
    activeTab, switchTab,
  } = useGraphEvents();

  const { threadId, setThreadId, resetThread } = useThread();
  const [convListOpen, setConvListOpen] = useState(false);

  const handleApprovalResolved = useCallback(
    (_decision: 'approve' | 'reject' | 'modify') => { clearApproval(); },
    [clearApproval]
  );

  const handleSelectThread = useCallback((id: string) => {
    setThreadId(id);
    setConvListOpen(false);
  }, [setThreadId]);

  return (
    <div className="min-h-screen bg-gray-950 flex flex-col text-white">

      {/* ── Header ─────────────────────────────────────────────────────────── */}
      <header className="flex-shrink-0 bg-gray-900 border-b border-gray-700 px-4 py-2.5
        flex items-center justify-between gap-4">

        <div className="flex items-center gap-3">
          {/* Conversation list toggle */}
          <button
            onClick={() => setConvListOpen((v) => !v)}
            className="p-1.5 text-gray-400 hover:text-white hover:bg-gray-700 rounded
              transition-colors"
            title={convListOpen ? 'Hide conversations' : 'Show conversations'}
            aria-label="Toggle conversation list"
          >
            {convListOpen
              ? <PanelLeftClose className="w-4 h-4" />
              : <PanelLeftOpen className="w-4 h-4" />
            }
          </button>

          {/* Logo */}
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 bg-blue-600 rounded-lg flex items-center justify-center flex-shrink-0">
              <MessageSquare className="w-4 h-4 text-white" />
            </div>
            <div className="hidden sm:block">
              <p className="text-sm font-semibold leading-tight">DataHarmony-AI</p>
              <p className="text-xs text-gray-500 leading-tight">Enterprise CRUD Orchestration Platform</p>
            </div>
          </div>

          <HubModeBadge />
        </div>

        {/* Health status */}
        <HealthStatus />
      </header>

      {/* ── Main layout ────────────────────────────────────────────────────── */}
      <div className="flex flex-1 overflow-hidden">

        {/* ConversationList — collapsible sidebar */}
        {convListOpen && (
          <aside className="flex-shrink-0 w-64 border-r border-gray-700">
            <ConversationList
              currentThreadId={threadId}
              onSelectThread={handleSelectThread}
              onNewConversation={resetThread}
            />
          </aside>
        )}

        {/* Chat column — grows to fill space */}
        <main className="flex-1 flex flex-col overflow-hidden p-3 min-w-0">

          {/* Approval card — floats above chat when pending */}
          {pendingApproval && (
            <div className="flex-shrink-0 mb-3">
              <ApprovalCard
                event={pendingApproval}
                onResolved={handleApprovalResolved}
              />
            </div>
          )}

          {/* Chat panel — takes remaining height */}
          <div className="flex-1 overflow-hidden">
            <ChatPanel threadId={threadId} onThreadCreated={setThreadId} />
          </div>

        </main>

        {/* Right panel — tabbed sidebar, fixed width */}
        <aside className="flex-shrink-0 w-80 p-3 overflow-hidden">
          <RightPanel
            activeTab={activeTab}
            onTabChange={switchTab}
            currentNode={currentNode}
            nodeHistory={nodeHistory}
            planState={planState}
            handoffHistory={handoffHistory}
            handoffCount={handoffCount}
            synthesisSummary={synthesisSummary}
            observabilityFeed={observabilityFeed}
            eventsBadge={eventsBadge}
            reportsBadge={reportsBadge}
          />
        </aside>

      </div>
    </div>
  );
}

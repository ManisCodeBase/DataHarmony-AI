import { useEffect, useRef } from 'react';
import { AlertTriangle, CheckCircle, XCircle, Zap, Info } from 'lucide-react';
import { ObservabilityEntry } from '../types/state';
import { SSEEvent } from '../types/events';

interface ObservabilityFeedProps {
  entries: ObservabilityEntry[];
}

function getEntryStyle(event: SSEEvent): { bg: string; icon: React.ReactNode; label: string } {
  switch (event.type) {
    case 'tool_error':
      return { bg: 'bg-red-50 border-l-2 border-red-400', icon: <XCircle className="w-3.5 h-3.5 text-red-500" />, label: 'ERROR' };
    case 'mcp_warning':
      return { bg: 'bg-yellow-50 border-l-2 border-yellow-400', icon: <AlertTriangle className="w-3.5 h-3.5 text-yellow-500" />, label: 'WARN' };
    case 'tool_result':
      return { bg: 'bg-green-50', icon: <CheckCircle className="w-3.5 h-3.5 text-green-500" />, label: 'TOOL' };
    case 'tool_call':
      return { bg: 'bg-blue-50', icon: <Zap className="w-3.5 h-3.5 text-blue-500" />, label: 'CALL' };
    case 'node_start':
    case 'node_end':
      return { bg: 'bg-gray-50', icon: <Info className="w-3.5 h-3.5 text-gray-400" />, label: 'NODE' };
    default:
      return { bg: 'bg-gray-50', icon: <Info className="w-3.5 h-3.5 text-gray-400" />, label: 'INFO' };
  }
}

function getEntryText(event: SSEEvent): string {
  switch (event.type) {
    case 'tool_call':
      return `→ ${(event as any).system}: ${(event as any).tool}`;
    case 'tool_result':
      return `✓ ${(event as any).tool} (${(event as any).success ? 'ok' : 'failed'})`;
    case 'tool_error':
      return `✗ ${(event as any).tool}: ${(event as any).error}`;
    case 'mcp_warning':
      return `⚠️ ${(event as any).system} unavailable`;
    case 'node_start':
      return `▶ ${(event as any).node}`;
    case 'node_end':
      return `■ ${(event as any).node} done`;
    case 'agent_message':
      return `💬 ${((event as any).content as string).slice(0, 60)}…`;
    case 'report_ready':
      return `📄 Report ready: ${(event as any).report_id}`;
    default:
      return event.type;
  }
}

export function ObservabilityFeed({ entries }: ObservabilityFeedProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [entries]);

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4 flex flex-col">
      <div className="flex items-center justify-between mb-2">
        <h2 className="text-sm font-semibold text-gray-800">Observability Feed</h2>
        <span className="text-xs text-gray-400">{entries.length}/50</span>
      </div>

      <div className="flex-1 overflow-y-auto space-y-0.5 font-mono">
        {entries.length === 0 ? (
          <p className="text-xs text-gray-400 text-center py-4">No events yet</p>
        ) : (
          [...entries].reverse().map((entry) => {
            const style = getEntryStyle(entry.event);
            return (
              <div
                key={entry.id}
                className={`flex items-center gap-2 px-2 py-1 rounded ${style.bg}`}
              >
                <span className="flex-shrink-0">{style.icon}</span>
                <span className="text-xs text-gray-500 flex-shrink-0 w-10">{style.label}</span>
                <span className="text-xs text-gray-700 truncate flex-1">
                  {getEntryText(entry.event)}
                </span>
                <span className="text-xs text-gray-400 flex-shrink-0">
                  {entry.timestamp ? new Date(entry.timestamp).toLocaleTimeString() : '--'}
                </span>
              </div>
            );
          })
        )}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}

/**
 * ConversationList — sidebar showing persisted conversation threads.
 *
 * Fetches from GET /api/conversations and lets the user:
 *   - Switch to a previous conversation (setThreadId)
 *   - Start a new conversation (resetThread)
 *   - Delete a conversation (DELETE /api/conversations/{id})
 *
 * Only rendered when HUB_MODE=v6_memory or higher.
 */

import { useEffect, useState, useCallback } from "react";

interface ConversationItem {
  thread_id: string;
  title: string | null;
  turn_count: number;
  last_activity: string;
  has_pending_approval: boolean;
}

interface Props {
  currentThreadId: string | null;
  onSelectThread: (threadId: string) => void;
  onNewConversation: () => void;
}

const HUB_BASE = import.meta.env.VITE_HUB_URL ?? "http://localhost:5000";

export function ConversationList({
  currentThreadId,
  onSelectThread,
  onNewConversation,
}: Props) {
  const [conversations, setConversations] = useState<ConversationItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchConversations = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetch(`${HUB_BASE}/api/conversations?limit=30`);
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      const data = await response.json();
      setConversations(data.conversations ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load conversations");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchConversations();
  }, [fetchConversations]);

  const handleDelete = useCallback(
    async (threadId: string, e: React.MouseEvent) => {
      e.stopPropagation();
      if (!window.confirm("Delete this conversation and all its history?")) return;
      try {
        await fetch(`${HUB_BASE}/api/conversations/${threadId}`, {
          method: "DELETE",
        });
        setConversations((prev) => prev.filter((c) => c.thread_id !== threadId));
        // If we deleted the active thread, start fresh
        if (threadId === currentThreadId) {
          onNewConversation();
        }
      } catch (err) {
        console.error("Delete failed:", err);
      }
    },
    [currentThreadId, onNewConversation]
  );

  function formatAge(isoDate: string): string {
    const diff = Date.now() - new Date(isoDate).getTime();
    const mins = Math.floor(diff / 60_000);
    if (mins < 60) return `${mins}m ago`;
    const hrs = Math.floor(mins / 60);
    if (hrs < 24) return `${hrs}h ago`;
    return `${Math.floor(hrs / 24)}d ago`;
  }

  return (
    <div className="flex flex-col h-full bg-gray-900 border-r border-gray-700 w-64 min-w-[16rem]">
      {/* Header */}
      <div className="flex items-center justify-between px-3 py-2 border-b border-gray-700">
        <span className="text-xs font-semibold text-gray-400 uppercase tracking-wider">
          Conversations
        </span>
        <button
          onClick={onNewConversation}
          title="New conversation"
          className="text-gray-400 hover:text-white transition-colors p-1 rounded hover:bg-gray-700"
          aria-label="Start new conversation"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
          </svg>
        </button>
      </div>

      {/* List */}
      <div className="flex-1 overflow-y-auto py-1">
        {loading && (
          <p className="text-xs text-gray-500 px-3 py-2">Loading…</p>
        )}
        {error && (
          <p className="text-xs text-red-400 px-3 py-2">{error}</p>
        )}
        {!loading && !error && conversations.length === 0 && (
          <p className="text-xs text-gray-600 px-3 py-2 italic">No conversations yet</p>
        )}
        {conversations.map((conv) => {
          const isActive = conv.thread_id === currentThreadId;
          return (
            <div
              key={conv.thread_id}
              onClick={() => onSelectThread(conv.thread_id)}
              className={`
                group flex items-start gap-2 px-3 py-2 cursor-pointer rounded mx-1 my-0.5
                transition-colors text-sm
                ${isActive
                  ? "bg-blue-600 text-white"
                  : "text-gray-300 hover:bg-gray-800"}
              `}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => e.key === "Enter" && onSelectThread(conv.thread_id)}
            >
              <div className="flex-1 min-w-0">
                <p className="truncate font-medium leading-tight">
                  {conv.title ?? "Untitled conversation"}
                </p>
                <p className={`text-xs mt-0.5 ${isActive ? "text-blue-200" : "text-gray-500"}`}>
                  {conv.turn_count} turn{conv.turn_count !== 1 ? "s" : ""} ·{" "}
                  {formatAge(conv.last_activity)}
                </p>
              </div>
              {/* Pending approval indicator */}
              {conv.has_pending_approval && (
                <span
                  title="Waiting for approval"
                  className="mt-0.5 w-2 h-2 rounded-full bg-yellow-400 flex-shrink-0 animate-pulse"
                />
              )}
              {/* Delete button — visible on hover */}
              <button
                onClick={(e) => void handleDelete(conv.thread_id, e)}
                title="Delete conversation"
                className={`
                  opacity-0 group-hover:opacity-100 transition-opacity
                  p-0.5 rounded hover:bg-red-600
                  ${isActive ? "text-blue-100" : "text-gray-500 hover:text-white"}
                `}
                aria-label="Delete conversation"
              >
                <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                    d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                </svg>
              </button>
            </div>
          );
        })}
      </div>

      {/* Refresh button */}
      <div className="border-t border-gray-700 px-3 py-2">
        <button
          onClick={() => void fetchConversations()}
          disabled={loading}
          className="text-xs text-gray-500 hover:text-gray-300 transition-colors disabled:opacity-50"
        >
          {loading ? "Refreshing…" : "↻ Refresh"}
        </button>
      </div>
    </div>
  );
}

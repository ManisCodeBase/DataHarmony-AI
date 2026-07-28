/**
 * ApprovalCard — HITL write-approval UI component.
 *
 * Rendered when the hub emits an `approval_required` SSE event.
 * Lets the user Approve, Reject, or Modify (with Monaco JSON editor) a
 * proposed write operation before the backend executes it.
 *
 * Edge cases handled:
 *   - 409 checkpoint_stale  → stale banner, buttons disabled
 *   - expires_at countdown  → turns orange < 2 min; shows "Expired" when past
 *   - Loading state          → buttons disabled while POST /resume is in-flight
 *   - diff_preview null      → graceful "New record" / "Proposed values" fallback
 *
 * Task: T207 (Wave 2 — HITL)
 */

import { useState, useEffect, useCallback, useRef } from "react";
import MonacoEditor from "@monaco-editor/react";
import ReactDiffViewer from "react-diff-viewer-continued";

export interface ApprovalRequiredEvent {
  type: "approval_required";
  thread_id: string;
  checkpoint_id: string;
  tool_name: string;
  system: "salesforce" | "sap" | "workday" | "jira" | "local";
  operation: "create" | "update" | "delete";
  tool_args: Record<string, unknown>;
  diff_preview: { before: Record<string, unknown> | null; after: Record<string, unknown> } | null;
  human_summary: string;
  proposed_at: string;
  expires_at: string;
  timestamp: string;
}

interface Props {
  event: ApprovalRequiredEvent;
  onResolved: (decision: "approve" | "reject" | "modify") => void;
}

const HUB_BASE = import.meta.env.VITE_HUB_URL ?? "http://localhost:5000";

const SYSTEM_COLORS: Record<string, string> = {
  salesforce: "bg-blue-600",
  sap:        "bg-amber-600",
  workday:    "bg-green-600",
  jira:       "bg-indigo-600",
  local:      "bg-gray-600",
};

const OP_COLORS: Record<string, string> = {
  create: "bg-emerald-500",
  update: "bg-yellow-500",
  delete: "bg-red-500",
};

function useCountdown(expiresAt: string) {
  const [secondsLeft, setSecondsLeft] = useState<number>(() =>
    Math.max(0, Math.floor((new Date(expiresAt).getTime() - Date.now()) / 1000))
  );

  useEffect(() => {
    const interval = setInterval(() => {
      const remaining = Math.max(
        0,
        Math.floor((new Date(expiresAt).getTime() - Date.now()) / 1000)
      );
      setSecondsLeft(remaining);
    }, 1000);
    return () => clearInterval(interval);
  }, [expiresAt]);

  const isExpired = secondsLeft === 0;
  const isWarning = secondsLeft > 0 && secondsLeft <= 120; // < 2 min
  const label = isExpired
    ? "Expired — waiting for auto-reject"
    : `${Math.floor(secondsLeft / 60)}:${String(secondsLeft % 60).padStart(2, "0")} remaining`;

  return { secondsLeft, isExpired, isWarning, label };
}

export function ApprovalCard({ event, onResolved }: Props) {
  const [mode, setMode] = useState<"review" | "modify">("review");
  const [loading, setLoading] = useState(false);
  const [staleError, setStaleError] = useState<string | null>(null);
  const [expandJson, setExpandJson] = useState(false);
  const [editorValue, setEditorValue] = useState<string>(
    JSON.stringify(event.tool_args, null, 2)
  );
  const [editorError, setEditorError] = useState<string | null>(null);
  const staleTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const { isExpired, isWarning, label: countdownLabel } = useCountdown(event.expires_at);

  // Auto-dismiss stale banner after 5 seconds
  useEffect(() => {
    if (staleError) {
      staleTimer.current = setTimeout(() => setStaleError(null), 5000);
      return () => {
        if (staleTimer.current) clearTimeout(staleTimer.current);
      };
    }
    return undefined;
  }, [staleError]);

  const postResume = useCallback(
    async (decision: "approve" | "reject" | "modify", args?: Record<string, unknown>) => {
      setLoading(true);
      try {
        const body: Record<string, unknown> = {
          decision,
          checkpoint_id: event.checkpoint_id,
        };
        if (decision === "modify" && args) body.args = args;

        const res = await fetch(
          `${HUB_BASE}/api/chat/${event.thread_id}/resume`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body),
          }
        );

        if (res.status === 409) {
          setStaleError(
            "This approval was already decided in another tab. Reload to see the current state."
          );
          return;
        }

        if (!res.ok) {
          const err = await res.text();
          setStaleError(`Resume failed: ${err}`);
          return;
        }

        onResolved(decision);
      } catch (err) {
        setStaleError(err instanceof Error ? err.message : "Network error");
      } finally {
        setLoading(false);
      }
    },
    [event.checkpoint_id, event.thread_id, onResolved]
  );

  const handleApprove = () => void postResume("approve");
  const handleReject = () => void postResume("reject");
  const handleModifySubmit = () => {
    let parsed: Record<string, unknown>;
    try {
      parsed = JSON.parse(editorValue) as Record<string, unknown>;
    } catch {
      setEditorError("Invalid JSON — please fix before submitting.");
      return;
    }
    setEditorError(null);
    void postResume("modify", parsed);
  };

  const isDisabled = loading || isExpired || staleError !== null;

  const systemColor = SYSTEM_COLORS[event.system] ?? "bg-gray-600";
  const opColor = OP_COLORS[event.operation] ?? "bg-gray-500";

  return (
    <div
      className={`
        rounded-xl border shadow-lg overflow-hidden
        ${isWarning ? "border-orange-500" : "border-yellow-400/60"}
        bg-gray-900 text-white
      `}
      role="dialog"
      aria-label="Write operation approval required"
    >
      {/* Header */}
      <div className="flex items-start justify-between gap-3 px-4 py-3 bg-gray-800 border-b border-gray-700">
        <div className="flex items-center gap-2 flex-wrap">
          <span className={`text-xs font-bold uppercase px-2 py-0.5 rounded ${systemColor}`}>
            {event.system}
          </span>
          <span className={`text-xs font-semibold uppercase px-2 py-0.5 rounded ${opColor}`}>
            {event.operation}
          </span>
          <span className="text-xs text-gray-400 font-mono">{event.tool_name}</span>
        </div>
        <div
          className={`text-xs font-mono whitespace-nowrap ${
            isExpired ? "text-red-400" : isWarning ? "text-orange-400 animate-pulse" : "text-gray-400"
          }`}
          aria-live="polite"
        >
          ⏱ {countdownLabel}
        </div>
      </div>

      {/* Summary */}
      <div className="px-4 py-3">
        <p className="text-sm font-medium text-white leading-snug">{event.human_summary}</p>
      </div>

      {/* Stale error banner */}
      {staleError && (
        <div className="mx-4 mb-3 px-3 py-2 rounded bg-red-900/60 border border-red-500 text-red-200 text-xs">
          ⚠ {staleError}
        </div>
      )}

      {/* Diff / JSON preview */}
      <div className="px-4 pb-3">
        {mode === "review" ? (
          <>
            {event.diff_preview ? (
              <div className="rounded overflow-hidden border border-gray-700 text-xs">
                {ReactDiffViewer ? (
                  <ReactDiffViewer
                    oldValue={
                      event.diff_preview.before
                        ? JSON.stringify(event.diff_preview.before, null, 2)
                        : ""
                    }
                    newValue={JSON.stringify(event.diff_preview.after, null, 2)}
                    splitView={false}
                    useDarkTheme
                    hideLineNumbers
                    showDiffOnly={false}
                    leftTitle={event.operation === "create" ? undefined : "Current"}
                    rightTitle={event.operation === "create" ? "New record" : "Proposed"}
                  />
                ) : (
                  <pre className="p-3 text-gray-300 overflow-auto max-h-48">
                    {JSON.stringify(event.diff_preview.after, null, 2)}
                  </pre>
                )}
              </div>
            ) : (
              <button
                onClick={() => setExpandJson((v) => !v)}
                className="text-xs text-blue-400 hover:text-blue-300 transition-colors"
              >
                {expandJson ? "Hide" : "Show"} proposed values ▾
              </button>
            )}
            {expandJson && !event.diff_preview && (
              <pre className="mt-2 p-3 rounded bg-gray-800 text-xs text-gray-300 overflow-auto max-h-48 border border-gray-700">
                {JSON.stringify(event.tool_args, null, 2)}
              </pre>
            )}
          </>
        ) : (
          /* Modify mode — Monaco editor */
          <div className="rounded overflow-hidden border border-blue-500">
            {MonacoEditor ? (
              <MonacoEditor
                height="200px"
                language="json"
                theme="vs-dark"
                value={editorValue}
                onChange={(val: string | undefined) => setEditorValue(val ?? "")}
                options={{ minimap: { enabled: false }, fontSize: 12, scrollBeyondLastLine: false }}
              />
            ) : (
              <textarea
                className="w-full h-48 bg-gray-800 text-gray-200 text-xs p-3 font-mono resize-none outline-none"
                value={editorValue}
                onChange={(e) => setEditorValue(e.target.value)}
                aria-label="Edit tool arguments as JSON"
              />
            )}
            {editorError && (
              <p className="px-3 py-1 text-xs text-red-400 bg-gray-800">{editorError}</p>
            )}
          </div>
        )}
      </div>

      {/* Action buttons */}
      <div className="flex items-center gap-2 px-4 py-3 bg-gray-800/50 border-t border-gray-700 flex-wrap">
        {mode === "review" ? (
          <>
            <button
              onClick={handleApprove}
              disabled={isDisabled}
              className="px-3 py-1.5 text-sm font-semibold rounded bg-emerald-600 hover:bg-emerald-500 disabled:opacity-40 disabled:cursor-not-allowed transition-colors focus:outline-none focus:ring-2 focus:ring-emerald-400"
              aria-label="Approve write operation"
            >
              {loading ? "…" : "✓ Approve"}
            </button>
            <button
              onClick={() => setMode("modify")}
              disabled={isDisabled}
              className="px-3 py-1.5 text-sm font-semibold rounded bg-blue-600 hover:bg-blue-500 disabled:opacity-40 disabled:cursor-not-allowed transition-colors focus:outline-none focus:ring-2 focus:ring-blue-400"
              aria-label="Modify tool arguments before approving"
            >
              ✏ Modify
            </button>
            <button
              onClick={handleReject}
              disabled={isDisabled}
              className="px-3 py-1.5 text-sm font-semibold rounded bg-red-700 hover:bg-red-600 disabled:opacity-40 disabled:cursor-not-allowed transition-colors focus:outline-none focus:ring-2 focus:ring-red-400"
              aria-label="Reject write operation"
            >
              ✕ Reject
            </button>
          </>
        ) : (
          <>
            <button
              onClick={handleModifySubmit}
              disabled={isDisabled}
              className="px-3 py-1.5 text-sm font-semibold rounded bg-blue-600 hover:bg-blue-500 disabled:opacity-40 disabled:cursor-not-allowed transition-colors focus:outline-none focus:ring-2 focus:ring-blue-400"
              aria-label="Submit modified arguments"
            >
              {loading ? "…" : "Submit Modified"}
            </button>
            <button
              onClick={() => { setMode("review"); setEditorError(null); }}
              disabled={loading}
              className="px-3 py-1.5 text-sm rounded text-gray-400 hover:text-white transition-colors focus:outline-none focus:ring-2 focus:ring-gray-400"
              aria-label="Cancel modify, return to review"
            >
              Cancel
            </button>
          </>
        )}

        {isExpired && !staleError && (
          <span className="ml-auto text-xs text-red-400">Auto-rejecting…</span>
        )}
      </div>
    </div>
  );
}

/**
 * useThread — persists the active thread_id in localStorage.
 *
 * Provides:
 *   threadId       current thread UUID (or null before first message)
 *   setThreadId    manually switch threads (used by ConversationList)
 *   resetThread    start a new conversation (generates a fresh UUID)
 *
 * The thread_id is included with every POST /api/chat request so the
 * backend can pass it to LangGraph as configurable.thread_id.
 */

import { useState, useCallback, useEffect } from "react";

const STORAGE_KEY = "hub_thread_id";

export function useThread() {
  const [threadId, setThreadIdState] = useState<string | null>(() => {
    try {
      return localStorage.getItem(STORAGE_KEY);
    } catch {
      return null;
    }
  });

  useEffect(() => {
    try {
      if (threadId) {
        localStorage.setItem(STORAGE_KEY, threadId);
      } else {
        localStorage.removeItem(STORAGE_KEY);
      }
    } catch {
      // localStorage may be blocked in some environments
    }
  }, [threadId]);

  const setThreadId = useCallback((id: string | null) => {
    setThreadIdState(id);
  }, []);

  const resetThread = useCallback(() => {
    // Setting null causes the next chat request to generate a new thread_id
    // from the server, which is then stored on first response.
    setThreadIdState(null);
    try {
      localStorage.removeItem(STORAGE_KEY);
    } catch {
      // ignore
    }
  }, []);

  /**
   * Persist a thread_id received from the server (e.g. from X-Thread-Id header).
   * Only stores if no current thread_id is set (avoids overwriting a loaded thread).
   */
  const persistFromServer = useCallback((serverThreadId: string) => {
    setThreadIdState((current) => {
      if (current) return current; // already have one, keep it
      return serverThreadId;
    });
  }, []);

  return { threadId, setThreadId, resetThread, persistFromServer };
}

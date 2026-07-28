import { useEffect, useRef, useCallback } from 'react';
import { API_BASE_URL } from '../api/client';
import { SSEEvent } from '../types/events';

export function useSSE(
  path: string,
  onEvent: (event: SSEEvent) => void,
  enabled = true,
): void {
  const onEventRef = useRef(onEvent);
  onEventRef.current = onEvent;

  useEffect(() => {
    if (!enabled) return;

    const es = new EventSource(`${API_BASE_URL}${path}`);

    es.onmessage = (e) => {
      try {
        const event = JSON.parse(e.data) as SSEEvent;
        onEventRef.current(event);
      } catch {
        // ignore
      }
    };

    es.onerror = () => {
      // EventSource auto-reconnects
    };

    return () => {
      es.close();
    };
  }, [path, enabled]);
}

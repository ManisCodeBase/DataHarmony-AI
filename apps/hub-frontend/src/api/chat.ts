import { API_BASE_URL } from './client';
import { SSEEvent } from '../types/events';

export async function* streamChat(
  message: string,
  onEvent: (event: SSEEvent) => void,
  threadId?: string,
): AsyncGenerator<void> {
  const response = await fetch(`${API_BASE_URL}/api/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, thread_id: threadId ?? null }),
  });

  if (!response.ok || !response.body) {
    throw new Error(`Chat API error: ${response.status}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop() ?? '';

    for (const line of lines) {
      if (line.startsWith('data: ')) {
        const data = line.slice(6).trim();
        if (data) {
          try {
            const event = JSON.parse(data) as SSEEvent;
            onEvent(event);
          } catch {
            // Ignore parse errors
          }
        }
      }
    }
    yield;
  }
}

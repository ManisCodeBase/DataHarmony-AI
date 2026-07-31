import { useState, useRef, useEffect, useCallback } from 'react';
import { Send, Loader2, FileDown, MessageSquare } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { streamChat } from '../api/chat';
import { ChatMessage } from '../types/state';
import { SSEEvent, AgentMessageEvent, ClarificationNeededEvent } from '../types/events';
import { API_BASE_URL } from '../api/client';

function generateId(): string {
  return `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

interface ChatPanelProps {
  threadId: string | null;
  onThreadCreated?: (id: string) => void;
}

export function ChatPanel({ threadId, onThreadCreated: _onThreadCreated }: Readonly<ChatPanelProps>) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const autoResize = useCallback(() => {
    const el = textareaRef.current;
    if (el) {
      el.style.height = 'auto';
      el.style.height = `${Math.min(el.scrollHeight, 120)}px`;
    }
  }, []);

  const sendMessage = useCallback(async () => {
    const text = input.trim();
    if (!text || isLoading) return;

    const userMsg: ChatMessage = {
      id: generateId(), role: 'user',
      content: text, timestamp: new Date().toISOString(),
    };
    const loadingMsg: ChatMessage = {
      id: generateId(), role: 'assistant',
      content: '', timestamp: new Date().toISOString(), isLoading: true,
    };

    setMessages((prev) => [...prev, userMsg, loadingMsg]);
    setInput('');
    if (textareaRef.current) textareaRef.current.style.height = '40px';
    setIsLoading(true);

    let assistantContent = '';
    let downloadUrl: string | undefined;
    let reportId: string | undefined;

    try {
      const stream = streamChat(text, (event: SSEEvent) => {
        if (event.type === 'agent_message') {
          const e = event as AgentMessageEvent;
          assistantContent = e.content;
          downloadUrl = e.download_url ?? undefined;
          reportId = e.report_id ?? undefined;
          setMessages((prev) => {
            const updated = [...prev];
            const idx = updated.findIndex((m) => m.isLoading);
            if (idx !== -1) {
              updated[idx] = { ...updated[idx], content: assistantContent, downloadUrl, reportId, isLoading: false };
            }
            return updated;
          });
        } else if (event.type === 'clarification_needed') {
          const e = event as ClarificationNeededEvent;
          setMessages((prev) => {
            const updated = [...prev];
            const idx = updated.findIndex((m) => m.isLoading);
            if (idx !== -1) {
              updated[idx] = { ...updated[idx], content: e.question, isLoading: false };
            }
            return updated;
          });
        } else if (event.type === 'error') {
          const message = (event as { type: string; message: string }).message;
          setMessages((prev) => {
            const updated = [...prev];
            const idx = updated.findIndex((m) => m.isLoading);
            if (idx !== -1) {
              updated[idx] = { ...updated[idx], content: `❌ Error: ${message}`, isLoading: false };
            }
            return updated;
          });
        }
      }, threadId ?? undefined);

      for await (const _ of stream) {
        // drains automatically
      }
    } catch (err) {
      setMessages((prev) => {
        const updated = [...prev];
        const idx = updated.findIndex((m) => m.isLoading);
        if (idx !== -1) {
          updated[idx] = { ...updated[idx], content: `❌ Failed to connect: ${(err as Error).message}`, isLoading: false };
        }
        return updated;
      });
    } finally {
      setIsLoading(false);
    }
  }, [input, isLoading, threadId]);

  return (
    <div className="flex flex-col h-full bg-gray-900 rounded-xl border border-gray-700">

      {/* Header */}
      <div className="px-4 py-2.5 border-b border-gray-700 flex items-center justify-between flex-shrink-0">
        <div className="flex items-center gap-2">
          <MessageSquare className="w-4 h-4 text-blue-400" />
          <h2 className="text-sm font-semibold text-white">Chat</h2>
        </div>
        {threadId && (
          <span className="text-xs text-gray-600 font-mono" title={threadId}>
            #{threadId.slice(0, 8)}
          </span>
        )}
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {messages.length === 0 && (
          <div className="text-center py-16 px-4">
            <p className="text-4xl mb-4">🤖</p>
            <p className="text-gray-400 text-sm font-medium mb-2">Ask me anything about your enterprise data</p>
            <div className="space-y-1.5 text-xs text-gray-600">
              <p>"Show me all Salesforce accounts with revenue over $1M"</p>
              <p>"List Workday employees and flag who's on leave"</p>
              <p>"Create a Jira issue for the Q3 release bug"</p>
            </div>
          </div>
        )}
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              className={`max-w-[88%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${
                msg.role === 'user'
                  ? 'bg-blue-600 text-white rounded-br-sm'
                  : 'bg-gray-800 text-gray-100 rounded-bl-sm border border-gray-700'
              }`}
            >
              {msg.isLoading ? (
                <div className="flex items-center gap-2 text-gray-400">
                  <Loader2 className="w-4 h-4 animate-spin" />
                  <span>Processing…</span>
                </div>
              ) : (
                <>
                  <div className="prose prose-invert prose-sm max-w-none">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {msg.content}
                    </ReactMarkdown>
                  </div>
                  {msg.downloadUrl && (
                    <a
                      href={`${API_BASE_URL}${msg.downloadUrl}`}
                      target="_blank"
                      rel="noreferrer"
                      className="mt-2 flex items-center gap-1.5 text-blue-300 hover:text-blue-200 text-xs font-medium"
                    >
                      <FileDown className="w-3.5 h-3.5" />
                      Download PDF Report
                    </a>
                  )}
                </>
              )}
            </div>
          </div>
        ))}
        <div ref={bottomRef} />
      </div>

      {/* Input bar */}
      <div className="border-t border-gray-700 p-3 flex-shrink-0">
        <div className="flex gap-2 items-end">
          <textarea
            ref={textareaRef}
            rows={1}
            value={input}
            onChange={(e) => { setInput(e.target.value); autoResize(); }}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                void sendMessage();
              }
            }}
            placeholder="Ask a question or request data… (Enter to send, Shift+Enter for newline)"
            disabled={isLoading}
            className="flex-1 bg-gray-800 border border-gray-600 rounded-xl px-3 py-2 text-sm
              text-gray-100 placeholder-gray-500 resize-none overflow-hidden
              focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent
              disabled:opacity-50 transition-colors"
            style={{ height: '40px', minHeight: '40px', maxHeight: '120px' }}
          />
          <button
            onClick={() => void sendMessage()}
            disabled={isLoading || !input.trim()}
            className="flex-shrink-0 bg-blue-600 text-white rounded-xl p-2.5
              hover:bg-blue-500 disabled:opacity-40 disabled:cursor-not-allowed
              transition-colors focus:outline-none focus:ring-2 focus:ring-blue-400"
            aria-label="Send message"
          >
            {isLoading
              ? <Loader2 className="w-4 h-4 animate-spin" />
              : <Send className="w-4 h-4" />
            }
          </button>
        </div>
      </div>
    </div>
  );
}

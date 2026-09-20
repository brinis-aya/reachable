import { useEffect, useRef, useState } from "react";

import { ChevronRightIcon, SparklesIcon, SpinnerIcon } from "./Icons";
import { useChat } from "../hooks/useChat";
import { ApiError } from "../services/api";
import type { ChatMessage } from "../types/chat";

export default function ChatPanel({ scanId }: { scanId: number }) {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState<string | null>(null);
  const chat = useChat(scanId);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, chat.isPending]);

  function send() {
    const message = draft.trim();
    if (!message || chat.isPending) {
      return;
    }
    setError(null);
    setDraft("");
    const history = messages;
    setMessages((prev) => [...prev, { role: "user", content: message }]);
    chat.mutate(
      { message, history },
      {
        onSuccess: (data) => {
          setMessages((prev) => [...prev, { role: "assistant", content: data.reply }]);
        },
        onError: (err) => {
          setError(
            err instanceof ApiError && err.status === 503
              ? "AI chat isn't configured (missing GEMINI_API_KEY)."
              : "Could not reach the assistant. Try again.",
          );
        },
      },
    );
  }

  if (!open) {
    return (
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 px-3 py-1.5 text-sm font-medium text-slate-300 transition-all hover:border-brand-500/40 hover:bg-brand-500/10 hover:text-brand-300"
      >
        <SparklesIcon className="h-4 w-4" />
        Ask about this scan
      </button>
    );
  }

  return (
    <div className="animate-fade-in-up flex flex-col overflow-hidden rounded-xl border border-white/5 bg-ink-850/80 backdrop-blur-sm">
      <div className="flex items-center justify-between border-b border-white/5 bg-white/[0.02] px-4 py-2.5">
        <div className="flex items-center gap-2 text-brand-400">
          <SparklesIcon className="h-3.5 w-3.5" />
          <h3 className="text-xs font-semibold uppercase tracking-wide">Ask about this scan</h3>
        </div>
        <button type="button" onClick={() => setOpen(false)} className="text-sm text-slate-400 hover:text-slate-200">
          Close
        </button>
      </div>

      <div ref={scrollRef} className="max-h-80 space-y-3 overflow-y-auto p-4">
        {messages.length === 0 && (
          <p className="text-xs text-slate-500">
            Ask things like "what should I fix first?" or "why is this marked unknown?" &mdash; answers are grounded
            in this scan's actual results, not general security advice.
          </p>
        )}
        {messages.map((msg, i) => (
          <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[85%] rounded-2xl px-3.5 py-2 text-sm ${
                msg.role === "user"
                  ? "bg-gradient-to-br from-brand-500 to-brand-700 text-white"
                  : "bg-white/5 text-slate-200"
              }`}
            >
              {msg.content}
            </div>
          </div>
        ))}
        {chat.isPending && (
          <div className="flex justify-start">
            <div className="flex items-center gap-2 rounded-2xl bg-white/5 px-3.5 py-2 text-sm text-slate-400">
              <SpinnerIcon className="h-3.5 w-3.5 text-brand-400" />
              Thinking...
            </div>
          </div>
        )}
        {error && <p className="text-xs text-red-400">{error}</p>}
      </div>

      <div className="flex items-center gap-2 border-t border-white/5 p-3">
        <input
          type="text"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              send();
            }
          }}
          placeholder="Ask a question about this scan..."
          className="flex-1 rounded-lg border border-white/10 bg-ink-900/60 px-3 py-2 text-sm text-slate-200 placeholder:text-slate-600 focus:border-brand-500/50 focus:outline-none"
        />
        <button
          type="button"
          onClick={send}
          disabled={chat.isPending || !draft.trim()}
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-brand-500 to-brand-700 text-white transition-all hover:brightness-110 disabled:opacity-40"
          aria-label="Send"
        >
          <ChevronRightIcon className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
}

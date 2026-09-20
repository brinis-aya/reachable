import { useEffect, useRef, useState } from "react";

import { ChevronRightIcon, SparklesIcon, SpinnerIcon } from "./Icons";
import { useChat } from "../hooks/useChat";
import { ApiError } from "../services/api";
import type { ChatMessage } from "../types/chat";

const QUICK_QUESTIONS = [
  "What should I fix first and why?",
  "Which of these are actually exploitable?",
  "Is anything here safe to ignore?",
];

interface ChatPanelProps {
  scanId: number;
  collapsed: boolean;
  onCollapsedChange: (collapsed: boolean) => void;
}

export default function ChatPanel({ scanId, collapsed, onCollapsedChange }: ChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState<string | null>(null);
  const chat = useChat(scanId);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, chat.isPending]);

  function sendMessage(message: string) {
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

  if (collapsed) {
    return (
      <button
        type="button"
        onClick={() => onCollapsedChange(false)}
        aria-label="Expand chat"
        className="animate-fade-in-up fixed top-[65px] right-0 z-20 flex h-[calc(100vh-65px)] w-10 flex-col items-center gap-3 border-l border-white/10 bg-ink-950/95 py-4 text-brand-400 shadow-2xl shadow-black/50 backdrop-blur-md transition-colors hover:bg-ink-900/95"
      >
        <ChevronRightIcon className="h-4 w-4 rotate-180" />
        <SparklesIcon className="h-3.5 w-3.5" />
        <span className="[writing-mode:vertical-rl] text-xs font-semibold uppercase tracking-wide">
          Ask about this scan
        </span>
      </button>
    );
  }

  return (
    <div className="animate-fade-in-up fixed top-[65px] right-0 z-20 flex h-[calc(100vh-65px)] w-full flex-col border-l border-white/10 bg-ink-950/95 shadow-2xl shadow-black/50 backdrop-blur-md sm:w-96">
      <div className="flex items-center justify-between gap-2 border-b border-white/5 bg-white/[0.02] px-4 py-2.5 text-brand-400">
        <div className="flex items-center gap-2">
          <SparklesIcon className="h-3.5 w-3.5" />
          <h3 className="text-xs font-semibold uppercase tracking-wide">Ask about this scan</h3>
        </div>
        <button
          type="button"
          onClick={() => onCollapsedChange(true)}
          aria-label="Collapse chat"
          className="text-slate-400 transition-colors hover:text-slate-200"
        >
          <ChevronRightIcon className="h-4 w-4" />
        </button>
      </div>

      <div ref={scrollRef} className="flex-1 space-y-3 overflow-y-auto p-4">
        {messages.length === 0 && (
          <div className="space-y-3">
            <p className="text-xs text-slate-500">
              Answers are grounded in this scan's actual results, not general security advice.
            </p>
            <div className="flex flex-col gap-2">
              {QUICK_QUESTIONS.map((q) => (
                <button
                  key={q}
                  type="button"
                  onClick={() => sendMessage(q)}
                  className="rounded-lg border border-white/10 px-3 py-2 text-left text-xs text-slate-300 transition-all hover:border-brand-500/40 hover:bg-brand-500/10 hover:text-brand-300"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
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
              sendMessage(draft.trim());
            }
          }}
          placeholder="Ask a question about this scan..."
          className="flex-1 rounded-lg border border-white/10 bg-ink-900/60 px-3 py-2 text-sm text-slate-200 placeholder:text-slate-600 focus:border-brand-500/50 focus:outline-none"
        />
        <button
          type="button"
          onClick={() => sendMessage(draft.trim())}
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

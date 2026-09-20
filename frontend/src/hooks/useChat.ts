import { useMutation } from "@tanstack/react-query";

import { apiPost } from "../services/api";
import type { ChatMessage } from "../types/chat";

interface ChatResponse {
  reply: string;
}

export function useChat(scanId: number) {
  return useMutation({
    mutationFn: ({ message, history }: { message: string; history: ChatMessage[] }) =>
      apiPost<ChatResponse>(`/scans/${scanId}/chat`, { message, history }),
  });
}

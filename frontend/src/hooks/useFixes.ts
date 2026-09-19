import { useMutation } from "@tanstack/react-query";

import { apiPost } from "../services/api";
import type { Fix } from "../types/fix";

export function useTriggerFix() {
  return useMutation({
    mutationFn: (vulnerabilityId: number) => apiPost<Fix>(`/vulnerabilities/${vulnerabilityId}/fix`),
  });
}

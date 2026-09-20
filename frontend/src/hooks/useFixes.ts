import { useMutation, useQuery } from "@tanstack/react-query";

import { apiGet, apiPost } from "../services/api";
import type { Fix } from "../types/fix";
import type { FixHistoryEntry } from "../types/fixHistory";

export function useTriggerFix() {
  return useMutation({
    mutationFn: (vulnerabilityId: number) => apiPost<Fix>(`/vulnerabilities/${vulnerabilityId}/fix`),
  });
}

export function useFixHistory(repositoryId: number, enabled: boolean) {
  return useQuery({
    queryKey: ["repositories", repositoryId, "fixes"],
    queryFn: () => apiGet<FixHistoryEntry[]>(`/repositories/${repositoryId}/fixes`),
    enabled,
    retry: false,
  });
}

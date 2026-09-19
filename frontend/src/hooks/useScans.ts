import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiGet, apiPost } from "../services/api";
import type { Scan } from "../types/scan";
import type { Vulnerability } from "../types/vulnerability";

export function useScans(repositoryId: number, enabled: boolean = true) {
  return useQuery({
    queryKey: ["repositories", repositoryId, "scans"],
    queryFn: () => apiGet<Scan[]>(`/repositories/${repositoryId}/scans`),
    enabled,
    retry: false,
  });
}

export function useTriggerScan(repositoryId: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => apiPost<Scan>(`/repositories/${repositoryId}/scans`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["repositories", repositoryId, "scans"] });
      queryClient.invalidateQueries({ queryKey: ["repositories"] });
    },
  });
}

export function useVulnerabilities(scanId: number | null) {
  return useQuery({
    queryKey: ["scans", scanId, "vulnerabilities"],
    queryFn: () => apiGet<Vulnerability[]>(`/scans/${scanId}/vulnerabilities`),
    enabled: scanId !== null,
  });
}

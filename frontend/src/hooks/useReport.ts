import { useQuery } from "@tanstack/react-query";

import { apiGet } from "../services/api";
import type { Report } from "../types/report";

export function useReport(scanId: number | null, enabled: boolean) {
  return useQuery({
    queryKey: ["scans", scanId, "report"],
    queryFn: () => apiGet<Report>(`/scans/${scanId}/report`),
    enabled: enabled && scanId !== null,
    retry: false,
  });
}

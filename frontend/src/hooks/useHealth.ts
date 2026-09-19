import { useQuery } from "@tanstack/react-query";

import { apiGet } from "../services/api";
import type { HealthResponse } from "../types/health";

export function useHealth() {
  return useQuery({
    queryKey: ["health"],
    queryFn: () => apiGet<HealthResponse>("/health"),
    retry: 1,
  });
}

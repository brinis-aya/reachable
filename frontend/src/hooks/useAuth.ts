import { useQuery, useQueryClient } from "@tanstack/react-query";

import { apiGet, apiPost, ApiError } from "../services/api";
import type { User } from "../types/user";

export function useMe() {
  return useQuery({
    queryKey: ["me"],
    queryFn: () => apiGet<User>("/auth/me"),
    retry: false,
    // Not being logged in is expected, not an error state to retry/alarm on.
    throwOnError: (error) => !(error instanceof ApiError && error.status === 401),
  });
}

export function useLogout() {
  const queryClient = useQueryClient();
  return async () => {
    await apiPost("/auth/logout");
    queryClient.setQueryData(["me"], undefined);
    queryClient.invalidateQueries({ queryKey: ["repositories"] });
  };
}

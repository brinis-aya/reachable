import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiDelete, apiGet, apiPost } from "../services/api";
import type { AvailableGitHubRepo, Repository } from "../types/repository";

export function useRepositories(enabled: boolean) {
  return useQuery({
    queryKey: ["repositories"],
    queryFn: () => apiGet<Repository[]>("/repositories"),
    enabled,
  });
}

export function useRepository(repositoryId: number, enabled: boolean = true) {
  return useQuery({
    queryKey: ["repositories", repositoryId],
    queryFn: () => apiGet<Repository>(`/repositories/${repositoryId}`),
    enabled,
    retry: false,
  });
}

export function useAvailableGitHubRepos(enabled: boolean) {
  return useQuery({
    queryKey: ["repositories", "github-available"],
    queryFn: () => apiGet<AvailableGitHubRepo[]>("/repositories/github/available"),
    enabled,
  });
}

export function useConnectRepository() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (githubRepoId: number) =>
      apiPost<Repository>("/repositories", { github_repo_id: githubRepoId }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["repositories"] });
    },
  });
}

export function useDisconnectRepository() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (repositoryId: number) => apiDelete(`/repositories/${repositoryId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["repositories"] });
    },
  });
}

export interface Repository {
  id: number;
  owner: string;
  name: string;
  default_branch: string;
  last_scanned_at: string | null;
}

export interface AvailableGitHubRepo {
  github_repo_id: number;
  owner: string;
  name: string;
  default_branch: string;
  private: boolean;
  already_connected: boolean;
}

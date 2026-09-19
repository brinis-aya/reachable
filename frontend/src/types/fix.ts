export type FixStatus = "pending" | "testing" | "passed" | "failed" | "reverted" | "pr_created";

export interface PullRequest {
  github_pr_number: number;
  url: string;
  status: string;
}

export interface Fix {
  id: number;
  vulnerability_id: number;
  scan_id: number;
  branch_name: string;
  from_version: string;
  to_version: string;
  status: FixStatus;
  failure_reason: string | null;
  pull_request: PullRequest | null;
}

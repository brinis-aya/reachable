import type { FixStatus, PullRequest } from "./fix";

export interface FixHistoryEntry {
  id: number;
  branch_name: string;
  from_version: string;
  to_version: string;
  status: FixStatus;
  failure_reason: string | null;
  created_at: string;
  dependency_name: string;
  osv_id: string;
  pull_request: PullRequest | null;
}

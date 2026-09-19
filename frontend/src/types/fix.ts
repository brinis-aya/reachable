export type FixStatus = "pending" | "testing" | "passed" | "failed" | "reverted" | "pr_created";

export interface Fix {
  id: number;
  vulnerability_id: number;
  scan_id: number;
  branch_name: string;
  from_version: string;
  to_version: string;
  status: FixStatus;
  failure_reason: string | null;
}

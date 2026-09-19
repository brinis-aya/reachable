export type ScanStatus = "pending" | "running" | "completed" | "failed";

export interface Scan {
  id: number;
  repository_id: number;
  status: ScanStatus;
  commit_sha: string | null;
  triggered_by: string;
  started_at: string | null;
  completed_at: string | null;
  error_message: string | null;
}

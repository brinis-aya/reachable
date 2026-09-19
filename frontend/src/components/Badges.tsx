import type { Priority, ReachabilityStatus } from "../types/vulnerability";

const PRIORITY_STYLES: Record<Priority, string> = {
  high: "bg-red-100 text-red-700",
  medium: "bg-amber-100 text-amber-700",
  low: "bg-slate-100 text-slate-600",
};

export function PriorityBadge({ priority }: { priority: Priority }) {
  return (
    <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${PRIORITY_STYLES[priority]}`}>{priority}</span>
  );
}

const REACHABILITY_STYLES: Record<ReachabilityStatus, string> = {
  reachable: "bg-red-100 text-red-700",
  not_reachable: "bg-emerald-100 text-emerald-700",
  unknown: "bg-slate-100 text-slate-600",
};

const REACHABILITY_LABELS: Record<ReachabilityStatus, string> = {
  reachable: "Reachable",
  not_reachable: "Not reachable",
  unknown: "Unknown",
};

export function ReachabilityBadge({ status }: { status: ReachabilityStatus | undefined }) {
  const resolved = status ?? "unknown";
  return (
    <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${REACHABILITY_STYLES[resolved]}`}>
      {REACHABILITY_LABELS[resolved]}
    </span>
  );
}

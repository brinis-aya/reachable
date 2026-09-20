import { AlertTriangleIcon, CheckCircleIcon, HelpCircleIcon } from "./Icons";
import type { Priority, ReachabilityStatus } from "../types/vulnerability";

const PRIORITY_STYLES: Record<Priority, string> = {
  high: "bg-red-500/10 text-red-300 ring-1 ring-inset ring-red-500/30",
  medium: "bg-amber-500/10 text-amber-300 ring-1 ring-inset ring-amber-500/30",
  low: "bg-slate-500/10 text-slate-400 ring-1 ring-inset ring-slate-500/20",
};

export function PriorityBadge({ priority }: { priority: Priority }) {
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-xs font-medium capitalize ${PRIORITY_STYLES[priority]}`}>
      {priority === "high" && (
        <span className="relative flex h-1.5 w-1.5">
          <span className="absolute inline-flex h-full w-full animate-ping-slow rounded-full bg-red-400" />
          <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-red-400" />
        </span>
      )}
      {priority}
    </span>
  );
}

const REACHABILITY_STYLES: Record<ReachabilityStatus, string> = {
  reachable: "bg-red-500/10 text-red-300 ring-1 ring-inset ring-red-500/30",
  not_reachable: "bg-emerald-500/10 text-emerald-300 ring-1 ring-inset ring-emerald-500/30",
  unknown: "bg-slate-500/10 text-slate-400 ring-1 ring-inset ring-slate-500/20",
};

const REACHABILITY_LABELS: Record<ReachabilityStatus, string> = {
  reachable: "Reachable",
  not_reachable: "Not reachable",
  unknown: "Unknown",
};

const REACHABILITY_ICONS: Record<ReachabilityStatus, typeof AlertTriangleIcon> = {
  reachable: AlertTriangleIcon,
  not_reachable: CheckCircleIcon,
  unknown: HelpCircleIcon,
};

export function ReachabilityBadge({ status }: { status: ReachabilityStatus | undefined }) {
  const resolved = status ?? "unknown";
  const Icon = REACHABILITY_ICONS[resolved];
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ${REACHABILITY_STYLES[resolved]}`}>
      <Icon className={`h-3 w-3 ${resolved === "reachable" ? "animate-pulse" : ""}`} />
      {REACHABILITY_LABELS[resolved]}
    </span>
  );
}

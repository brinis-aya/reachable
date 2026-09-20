import { AlertTriangleIcon, CheckCircleIcon, HelpCircleIcon } from "./Icons";
import type { Priority, ReachabilityStatus } from "../types/vulnerability";

const PRIORITY_STYLES: Record<Priority, string> = {
  high: "bg-red-50 text-red-700 ring-1 ring-inset ring-red-200",
  medium: "bg-amber-50 text-amber-700 ring-1 ring-inset ring-amber-200",
  low: "bg-slate-100 text-slate-600 ring-1 ring-inset ring-slate-200",
};

export function PriorityBadge({ priority }: { priority: Priority }) {
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium capitalize ${PRIORITY_STYLES[priority]}`}>
      {priority === "high" && <span className="h-1.5 w-1.5 rounded-full bg-red-500" />}
      {priority}
    </span>
  );
}

const REACHABILITY_STYLES: Record<ReachabilityStatus, string> = {
  reachable: "bg-red-50 text-red-700 ring-1 ring-inset ring-red-200",
  not_reachable: "bg-emerald-50 text-emerald-700 ring-1 ring-inset ring-emerald-200",
  unknown: "bg-slate-100 text-slate-600 ring-1 ring-inset ring-slate-200",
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
      <Icon className="h-3 w-3" />
      {REACHABILITY_LABELS[resolved]}
    </span>
  );
}

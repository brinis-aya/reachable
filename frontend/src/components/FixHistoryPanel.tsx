import { GitBranchIcon, GitPullRequestIcon } from "./Icons";
import { TableSkeleton } from "./Skeleton";
import { useFixHistory } from "../hooks/useFixes";
import { formatRelativeTime } from "../utils/format";

const STATUS_STYLES: Record<string, string> = {
  pr_created: "bg-emerald-500/10 text-emerald-300 ring-1 ring-inset ring-emerald-500/30",
  passed: "bg-amber-500/10 text-amber-300 ring-1 ring-inset ring-amber-500/30",
  reverted: "bg-red-500/10 text-red-300 ring-1 ring-inset ring-red-500/30",
  failed: "bg-red-500/10 text-red-300 ring-1 ring-inset ring-red-500/30",
  testing: "bg-slate-500/10 text-slate-400 ring-1 ring-inset ring-slate-500/20",
  pending: "bg-slate-500/10 text-slate-400 ring-1 ring-inset ring-slate-500/20",
};

const STATUS_LABELS: Record<string, string> = {
  pr_created: "PR opened",
  passed: "Tests passed",
  reverted: "Reverted",
  failed: "Failed",
  testing: "Testing...",
  pending: "Pending",
};

export default function FixHistoryPanel({ repositoryId }: { repositoryId: number }) {
  const { data: fixes, isLoading, isError } = useFixHistory(repositoryId, true);

  if (isLoading) {
    return <TableSkeleton />;
  }

  if (isError) {
    return <p className="text-sm text-red-400">Could not load fix history.</p>;
  }

  if (!fixes || fixes.length === 0) {
    return null;
  }

  return (
    <div className="animate-fade-in-up overflow-hidden rounded-xl border border-white/5 bg-ink-850/80 backdrop-blur-sm">
      <div className="flex items-center gap-2 border-b border-white/5 bg-white/[0.02] px-4 py-2.5">
        <GitBranchIcon className="h-3.5 w-3.5 text-slate-500" />
        <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Fix history</h3>
      </div>
      <ul className="stagger divide-y divide-white/5">
        {fixes.map((fix) => (
          <li key={fix.id} className="flex items-center justify-between px-4 py-3 transition-colors hover:bg-white/[0.03]">
            <div>
              <p className="text-sm text-slate-200">
                {fix.dependency_name}: {fix.from_version} &rarr; {fix.to_version}
              </p>
              <p className="text-xs text-slate-500">
                {fix.osv_id} &middot; {formatRelativeTime(fix.created_at)}
              </p>
            </div>
            <div className="text-right">
              <span
                className={`rounded-full px-2 py-0.5 text-xs font-medium ${STATUS_STYLES[fix.status] ?? "bg-slate-500/10 text-slate-400"}`}
              >
                {STATUS_LABELS[fix.status] ?? fix.status}
              </span>
              {fix.pull_request && (
                <a
                  href={fix.pull_request.url}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-1 flex items-center justify-end gap-1 text-xs text-slate-400 hover:underline"
                >
                  <GitPullRequestIcon className="h-3 w-3" />#{fix.pull_request.github_pr_number}
                </a>
              )}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

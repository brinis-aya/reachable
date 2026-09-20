import { GitBranchIcon, GitPullRequestIcon } from "./Icons";
import { TableSkeleton } from "./Skeleton";
import { useFixHistory } from "../hooks/useFixes";
import { formatRelativeTime } from "../utils/format";

const STATUS_STYLES: Record<string, string> = {
  pr_created: "bg-emerald-50 text-emerald-700 ring-1 ring-inset ring-emerald-200",
  passed: "bg-amber-50 text-amber-700 ring-1 ring-inset ring-amber-200",
  reverted: "bg-red-50 text-red-700 ring-1 ring-inset ring-red-200",
  failed: "bg-red-50 text-red-700 ring-1 ring-inset ring-red-200",
  testing: "bg-slate-100 text-slate-600 ring-1 ring-inset ring-slate-200",
  pending: "bg-slate-100 text-slate-600 ring-1 ring-inset ring-slate-200",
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
    return <p className="text-sm text-red-600">Could not load fix history.</p>;
  }

  if (!fixes || fixes.length === 0) {
    return null;
  }

  return (
    <div className="animate-fade-in overflow-hidden rounded-xl border border-slate-200 bg-white">
      <div className="flex items-center gap-2 border-b border-slate-200 bg-slate-50/80 px-4 py-2.5">
        <GitBranchIcon className="h-3.5 w-3.5 text-slate-400" />
        <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Fix history</h3>
      </div>
      <ul className="divide-y divide-slate-100">
        {fixes.map((fix) => (
          <li key={fix.id} className="flex items-center justify-between px-4 py-3 transition-colors hover:bg-slate-50/70">
            <div>
              <p className="text-sm text-slate-800">
                {fix.dependency_name}: {fix.from_version} &rarr; {fix.to_version}
              </p>
              <p className="text-xs text-slate-400">
                {fix.osv_id} &middot; {formatRelativeTime(fix.created_at)}
              </p>
            </div>
            <div className="text-right">
              <span
                className={`rounded-full px-2 py-0.5 text-xs font-medium ${STATUS_STYLES[fix.status] ?? "bg-slate-100 text-slate-600"}`}
              >
                {STATUS_LABELS[fix.status] ?? fix.status}
              </span>
              {fix.pull_request && (
                <a
                  href={fix.pull_request.url}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-1 flex items-center justify-end gap-1 text-xs text-slate-500 hover:underline"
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

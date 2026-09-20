import { useFixHistory } from "../hooks/useFixes";
import { formatRelativeTime } from "../utils/format";

const STATUS_STYLES: Record<string, string> = {
  pr_created: "bg-emerald-100 text-emerald-700",
  passed: "bg-amber-100 text-amber-700",
  reverted: "bg-red-100 text-red-700",
  failed: "bg-red-100 text-red-700",
  testing: "bg-slate-100 text-slate-600",
  pending: "bg-slate-100 text-slate-600",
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
    return <p className="text-sm text-slate-500">Loading fix history...</p>;
  }

  if (isError) {
    return <p className="text-sm text-red-600">Could not load fix history.</p>;
  }

  if (!fixes || fixes.length === 0) {
    return null;
  }

  return (
    <div className="rounded-lg border border-slate-200 bg-white">
      <div className="border-b border-slate-200 px-4 py-2">
        <h3 className="text-sm font-medium text-slate-900">Fix history</h3>
      </div>
      <ul className="divide-y divide-slate-100">
        {fixes.map((fix) => (
          <li key={fix.id} className="flex items-center justify-between px-4 py-3">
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
                  className="mt-1 block text-xs text-slate-500 hover:underline"
                >
                  #{fix.pull_request.github_pr_number}
                </a>
              )}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

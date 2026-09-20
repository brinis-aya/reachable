import { Link } from "react-router-dom";

import ConnectRepositoryPanel from "../components/ConnectRepositoryPanel";
import { useMe } from "../hooks/useAuth";
import { useDisconnectRepository, useRepositories } from "../hooks/useRepositories";
import { githubLoginUrl } from "../services/api";
import type { VulnerabilitySummary } from "../types/repository";
import { formatRelativeTime } from "../utils/format";

function VulnerabilitySummaryBadges({ summary }: { summary: VulnerabilitySummary | null }) {
  if (!summary) {
    return null;
  }
  if (summary.high === 0 && summary.medium === 0 && summary.low === 0) {
    return <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-xs font-medium text-emerald-700">clean</span>;
  }
  return (
    <div className="flex items-center gap-1">
      {summary.high > 0 && (
        <span className="rounded-full bg-red-100 px-2 py-0.5 text-xs font-medium text-red-700">{summary.high} high</span>
      )}
      {summary.medium > 0 && (
        <span className="rounded-full bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-700">
          {summary.medium} med
        </span>
      )}
      {summary.low > 0 && (
        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-600">{summary.low} low</span>
      )}
    </div>
  );
}

function SignedOutView() {
  return (
    <div className="rounded-lg border border-dashed border-slate-300 bg-white p-10 text-center">
      <p className="text-sm text-slate-600">Connect your GitHub account to start scanning repositories.</p>
      <a
        href={githubLoginUrl()}
        className="mt-4 inline-block rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-700"
      >
        Connect GitHub
      </a>
    </div>
  );
}

function RepositoryList() {
  const { data: repositories, isLoading, isError } = useRepositories(true);
  const disconnectRepository = useDisconnectRepository();

  if (isLoading) {
    return <p className="text-sm text-slate-500">Loading repositories...</p>;
  }

  if (isError) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-6 text-center">
        <p className="text-sm text-red-700">Could not load your repositories. Try refreshing the page.</p>
      </div>
    );
  }

  if (!repositories || repositories.length === 0) {
    return (
      <div className="rounded-lg border border-dashed border-slate-300 bg-white p-10 text-center">
        <p className="text-sm text-slate-500">No repositories connected yet.</p>
      </div>
    );
  }

  return (
    <ul className="divide-y divide-slate-100 rounded-lg border border-slate-200 bg-white">
      {repositories.map((repo) => (
        <li key={repo.id} className="flex items-center justify-between px-4 py-3 hover:bg-slate-50">
          <Link to={`/repositories/${repo.id}`} className="flex flex-1 items-center gap-3 text-sm text-slate-800">
            <span>
              {repo.owner}/{repo.name}
            </span>
            <VulnerabilitySummaryBadges summary={repo.vulnerability_summary} />
          </Link>
          <div className="flex items-center gap-4">
            <span className="text-xs text-slate-400">
              {repo.last_scanned_at ? `Scanned ${formatRelativeTime(repo.last_scanned_at)}` : "Never scanned"}
            </span>
            <button
              type="button"
              onClick={() => {
                if (window.confirm(`Disconnect ${repo.owner}/${repo.name}? This won't delete anything on GitHub.`)) {
                  disconnectRepository.mutate(repo.id);
                }
              }}
              className="text-xs text-slate-400 hover:text-red-600"
            >
              Disconnect
            </button>
          </div>
        </li>
      ))}
    </ul>
  );
}

export default function Dashboard() {
  const { data: user, isLoading: isLoadingUser } = useMe();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Connected repositories</h1>
        <p className="mt-1 text-sm text-slate-500">
          Connect a GitHub repository to start scanning its dependencies for known vulnerabilities.
        </p>
      </div>

      {isLoadingUser ? (
        <p className="text-sm text-slate-500">Loading...</p>
      ) : user ? (
        <div className="space-y-4">
          <RepositoryList />
          <ConnectRepositoryPanel />
        </div>
      ) : (
        <SignedOutView />
      )}
    </div>
  );
}

import { Link } from "react-router-dom";

import ConnectRepositoryPanel from "../components/ConnectRepositoryPanel";
import { useMe } from "../hooks/useAuth";
import { useRepositories } from "../hooks/useRepositories";
import { githubLoginUrl } from "../services/api";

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
  const { data: repositories, isLoading } = useRepositories(true);

  if (isLoading) {
    return <p className="text-sm text-slate-500">Loading repositories...</p>;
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
        <li key={repo.id}>
          <Link
            to={`/repositories/${repo.id}`}
            className="flex items-center justify-between px-4 py-3 hover:bg-slate-50"
          >
            <span className="text-sm text-slate-800">
              {repo.owner}/{repo.name}
            </span>
            <span className="text-xs text-slate-400">
              {repo.last_scanned_at ? `Last scanned ${repo.last_scanned_at}` : "Never scanned"}
            </span>
          </Link>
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

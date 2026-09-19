import { useState } from "react";

import { useAvailableGitHubRepos, useConnectRepository } from "../hooks/useRepositories";

export default function ConnectRepositoryPanel() {
  const [open, setOpen] = useState(false);
  const { data: availableRepos, isLoading, isError } = useAvailableGitHubRepos(open);
  const connectRepository = useConnectRepository();

  if (!open) {
    return (
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-700"
      >
        Connect a repository
      </button>
    );
  }

  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-sm font-medium text-slate-900">Your GitHub repositories</h3>
        <button type="button" onClick={() => setOpen(false)} className="text-sm text-slate-500 hover:text-slate-700">
          Close
        </button>
      </div>

      {isLoading && <p className="text-sm text-slate-500">Loading repositories from GitHub...</p>}
      {isError && <p className="text-sm text-red-600">Could not load repositories from GitHub.</p>}

      <ul className="divide-y divide-slate-100">
        {availableRepos?.map((repo) => (
          <li key={repo.github_repo_id} className="flex items-center justify-between py-2">
            <span className="text-sm text-slate-800">
              {repo.owner}/{repo.name}
              {repo.private && <span className="ml-2 text-xs text-slate-400">private</span>}
            </span>
            <button
              type="button"
              disabled={repo.already_connected || connectRepository.isPending}
              onClick={() => connectRepository.mutate(repo.github_repo_id)}
              className="rounded-md border border-slate-300 px-3 py-1 text-xs font-medium text-slate-700 disabled:opacity-50"
            >
              {repo.already_connected ? "Connected" : "Connect"}
            </button>
          </li>
        ))}
      </ul>

      {availableRepos?.length === 0 && <p className="text-sm text-slate-500">No repositories found.</p>}
    </div>
  );
}

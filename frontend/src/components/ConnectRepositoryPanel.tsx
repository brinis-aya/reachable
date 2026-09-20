import { useState } from "react";

import { CheckCircleIcon, SpinnerIcon } from "./Icons";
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
        className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-slate-700"
      >
        + Connect a repository
      </button>
    );
  }

  return (
    <div className="animate-fade-in overflow-hidden rounded-xl border border-slate-200 bg-white">
      <div className="flex items-center justify-between border-b border-slate-200 bg-slate-50/80 px-4 py-2.5">
        <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Your GitHub repositories</h3>
        <button type="button" onClick={() => setOpen(false)} className="text-sm text-slate-500 hover:text-slate-700">
          Close
        </button>
      </div>

      <div className="p-2">
        {isLoading && (
          <div className="flex items-center gap-2 p-3 text-sm text-slate-500">
            <SpinnerIcon className="h-4 w-4 text-brand-500" />
            Loading repositories from GitHub...
          </div>
        )}
        {isError && <p className="p-3 text-sm text-red-600">Could not load repositories from GitHub.</p>}

        <ul className="divide-y divide-slate-100">
          {availableRepos?.map((repo) => (
            <li key={repo.github_repo_id} className="flex items-center justify-between rounded-lg px-2 py-2 hover:bg-slate-50">
              <span className="text-sm text-slate-800">
                {repo.owner}/{repo.name}
                {repo.private && (
                  <span className="ml-2 rounded-full bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-500">
                    private
                  </span>
                )}
              </span>
              <button
                type="button"
                disabled={repo.already_connected || connectRepository.isPending}
                onClick={() => connectRepository.mutate(repo.github_repo_id)}
                className={`inline-flex items-center gap-1 rounded-md border px-3 py-1 text-xs font-medium transition-colors disabled:opacity-60 ${
                  repo.already_connected
                    ? "border-emerald-200 bg-emerald-50 text-emerald-700"
                    : "border-slate-300 text-slate-700 hover:border-brand-300 hover:bg-brand-50 hover:text-brand-700"
                }`}
              >
                {repo.already_connected && <CheckCircleIcon className="h-3 w-3" />}
                {repo.already_connected ? "Connected" : "Connect"}
              </button>
            </li>
          ))}
        </ul>

        {availableRepos?.length === 0 && <p className="p-3 text-sm text-slate-500">No repositories found.</p>}
      </div>
    </div>
  );
}

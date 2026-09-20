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
        className="inline-flex items-center gap-2 rounded-lg border border-white/10 bg-ink-850 px-4 py-2 text-sm font-medium text-slate-200 transition-all hover:border-brand-500/40 hover:bg-ink-800 hover:text-white"
      >
        + Connect a repository
      </button>
    );
  }

  return (
    <div className="animate-fade-in-up overflow-hidden rounded-xl border border-white/5 bg-ink-850/80 backdrop-blur-sm">
      <div className="flex items-center justify-between border-b border-white/5 bg-white/[0.02] px-4 py-2.5">
        <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Your GitHub repositories</h3>
        <button type="button" onClick={() => setOpen(false)} className="text-sm text-slate-400 hover:text-slate-200">
          Close
        </button>
      </div>

      <div className="p-2">
        {isLoading && (
          <div className="flex items-center gap-2 p-3 text-sm text-slate-400">
            <SpinnerIcon className="h-4 w-4 text-brand-400" />
            Loading repositories from GitHub...
          </div>
        )}
        {isError && <p className="p-3 text-sm text-red-400">Could not load repositories from GitHub.</p>}

        <ul className="stagger divide-y divide-white/5">
          {availableRepos?.map((repo) => (
            <li key={repo.github_repo_id} className="flex items-center justify-between rounded-lg px-2 py-2 transition-colors hover:bg-white/[0.03]">
              <span className="text-sm text-slate-200">
                {repo.owner}/{repo.name}
                {repo.private && (
                  <span className="ml-2 rounded-full bg-white/5 px-1.5 py-0.5 text-[10px] font-medium text-slate-400">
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
                    ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
                    : "border-white/10 text-slate-300 hover:border-brand-500/40 hover:bg-brand-500/10 hover:text-brand-300"
                }`}
              >
                {repo.already_connected && <CheckCircleIcon className="h-3 w-3" />}
                {repo.already_connected ? "Connected" : "Connect"}
              </button>
            </li>
          ))}
        </ul>

        {availableRepos?.length === 0 && <p className="p-3 text-sm text-slate-400">No repositories found.</p>}
      </div>
    </div>
  );
}

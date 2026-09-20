import { useMemo } from "react";
import { Link } from "react-router-dom";

import ConnectRepositoryPanel from "../components/ConnectRepositoryPanel";
import {
  AlertTriangleIcon,
  ChevronRightIcon,
  ShieldCheckIcon,
  ShieldIcon,
  TrashIcon,
} from "../components/Icons";
import { RepositoryListSkeleton } from "../components/Skeleton";
import { useMe } from "../hooks/useAuth";
import { useDisconnectRepository, useRepositories } from "../hooks/useRepositories";
import { githubLoginUrl } from "../services/api";
import type { Repository, VulnerabilitySummary } from "../types/repository";
import { formatRelativeTime } from "../utils/format";

function VulnerabilitySummaryBadges({ summary }: { summary: VulnerabilitySummary | null }) {
  if (!summary) {
    return <span className="text-xs text-slate-500">Not scanned yet</span>;
  }
  if (summary.high === 0 && summary.medium === 0 && summary.low === 0) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/10 px-2 py-0.5 text-xs font-medium text-emerald-300 ring-1 ring-inset ring-emerald-500/30">
        <ShieldCheckIcon className="h-3 w-3" />
        clean
      </span>
    );
  }
  return (
    <div className="flex items-center gap-1">
      {summary.high > 0 && (
        <span className="rounded-full bg-red-500/10 px-2 py-0.5 text-xs font-medium text-red-300 ring-1 ring-inset ring-red-500/30">
          {summary.high} high
        </span>
      )}
      {summary.medium > 0 && (
        <span className="rounded-full bg-amber-500/10 px-2 py-0.5 text-xs font-medium text-amber-300 ring-1 ring-inset ring-amber-500/30">
          {summary.medium} med
        </span>
      )}
      {summary.low > 0 && (
        <span className="rounded-full bg-slate-500/10 px-2 py-0.5 text-xs font-medium text-slate-400 ring-1 ring-inset ring-slate-500/20">
          {summary.low} low
        </span>
      )}
    </div>
  );
}

function StatsBar({ repositories }: { repositories: Repository[] }) {
  const stats = useMemo(() => {
    const totals = { high: 0, medium: 0, low: 0, scanned: 0 };
    for (const repo of repositories) {
      if (repo.vulnerability_summary) {
        totals.high += repo.vulnerability_summary.high;
        totals.medium += repo.vulnerability_summary.medium;
        totals.low += repo.vulnerability_summary.low;
        totals.scanned += 1;
      }
    }
    return totals;
  }, [repositories]);

  if (repositories.length === 0) {
    return null;
  }

  const cards = [
    { label: "Repositories", value: repositories.length, accent: "text-slate-100", glow: "" },
    {
      label: "High priority",
      value: stats.high,
      accent: stats.high > 0 ? "text-red-400" : "text-slate-100",
      glow: stats.high > 0 ? "shadow-[0_0_20px_-4px_rgba(248,113,113,0.35)]" : "",
    },
    {
      label: "Medium priority",
      value: stats.medium,
      accent: stats.medium > 0 ? "text-amber-400" : "text-slate-100",
      glow: "",
    },
    { label: "Scanned", value: `${stats.scanned}/${repositories.length}`, accent: "text-slate-100", glow: "" },
  ];

  return (
    <div className="stagger grid grid-cols-2 gap-3 sm:grid-cols-4">
      {cards.map((card) => (
        <div
          key={card.label}
          className={`rounded-xl border border-white/5 bg-ink-850/80 p-4 backdrop-blur-sm transition-shadow ${card.glow}`}
        >
          <p className={`text-2xl font-semibold tabular-nums ${card.accent}`}>{card.value}</p>
          <p className="mt-0.5 text-xs text-slate-500">{card.label}</p>
        </div>
      ))}
    </div>
  );
}

function SignedOutView() {
  return (
    <div className="animate-fade-in-up flex flex-col items-center gap-4 rounded-2xl border border-dashed border-white/10 bg-ink-900/60 p-14 text-center">
      <span className="relative flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-brand-400 to-brand-700 text-white shadow-xl shadow-brand-600/40">
        <ShieldIcon className="h-7 w-7" />
        <span className="absolute inset-0 -z-10 animate-glow-pulse rounded-2xl" />
      </span>
      <div>
        <p className="text-base font-medium text-slate-100">Connect your GitHub account</p>
        <p className="mt-1 text-sm text-slate-400">Scan your repositories' dependencies for known vulnerabilities.</p>
      </div>
      <a
        href={githubLoginUrl()}
        className="mt-2 inline-flex items-center gap-2 rounded-lg bg-gradient-to-br from-brand-500 to-brand-700 px-5 py-2.5 text-sm font-medium text-white shadow-lg shadow-brand-600/30 transition-all hover:shadow-brand-600/50 hover:brightness-110"
      >
        Connect GitHub
      </a>
    </div>
  );
}

function RepositoryCard({ repo }: { repo: Repository }) {
  const disconnectRepository = useDisconnectRepository();
  const hasHighPriority = (repo.vulnerability_summary?.high ?? 0) > 0;

  return (
    <li
      className={`group relative overflow-hidden rounded-xl border bg-ink-850/80 backdrop-blur-sm transition-all hover:-translate-y-0.5 ${
        hasHighPriority
          ? "border-red-500/20 hover:border-red-500/40 hover:shadow-[0_0_24px_-6px_rgba(248,113,113,0.35)]"
          : "border-white/5 hover:border-brand-500/30 hover:shadow-[0_0_24px_-6px_rgba(124,58,237,0.35)]"
      }`}
    >
      {hasHighPriority && <div className="absolute inset-y-0 left-0 w-1 bg-gradient-to-b from-red-400 to-red-600" />}
      <Link to={`/repositories/${repo.id}`} className="flex items-center justify-between gap-4 p-4 pl-5">
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <span className="truncate text-sm font-medium text-slate-100">
              {repo.owner}/{repo.name}
            </span>
            {hasHighPriority && <AlertTriangleIcon className="h-3.5 w-3.5 shrink-0 text-red-400" />}
          </div>
          <div className="mt-1.5 flex items-center gap-3">
            <VulnerabilitySummaryBadges summary={repo.vulnerability_summary} />
            <span className="text-xs text-slate-500">
              {repo.last_scanned_at ? `Scanned ${formatRelativeTime(repo.last_scanned_at)}` : ""}
            </span>
          </div>
        </div>
        <div className="flex shrink-0 items-center gap-3">
          <button
            type="button"
            onClick={(e) => {
              e.preventDefault();
              if (window.confirm(`Disconnect ${repo.owner}/${repo.name}? This won't delete anything on GitHub.`)) {
                disconnectRepository.mutate(repo.id);
              }
            }}
            className="rounded-md p-1.5 text-slate-600 opacity-0 transition-all hover:bg-red-500/10 hover:text-red-400 group-hover:opacity-100"
            aria-label="Disconnect repository"
          >
            <TrashIcon className="h-3.5 w-3.5" />
          </button>
          <ChevronRightIcon className="h-4 w-4 text-slate-600 transition-transform group-hover:translate-x-0.5 group-hover:text-brand-400" />
        </div>
      </Link>
    </li>
  );
}

function RepositoryList() {
  const { data: repositories, isLoading, isError } = useRepositories(true);

  if (isLoading) {
    return <RepositoryListSkeleton />;
  }

  if (isError) {
    return (
      <div className="rounded-xl border border-red-500/20 bg-red-500/5 p-6 text-center">
        <p className="text-sm text-red-300">Could not load your repositories. Try refreshing the page.</p>
      </div>
    );
  }

  if (!repositories || repositories.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-white/10 bg-ink-900/60 p-10 text-center">
        <p className="text-sm text-slate-400">No repositories connected yet — pick one below to get started.</p>
      </div>
    );
  }

  return (
    <>
      <StatsBar repositories={repositories} />
      <ul className="stagger mt-4 space-y-2">
        {repositories.map((repo) => (
          <RepositoryCard key={repo.id} repo={repo} />
        ))}
      </ul>
    </>
  );
}

export default function Dashboard() {
  const { data: user, isLoading: isLoadingUser } = useMe();

  return (
    <div className="space-y-6">
      <div className="animate-fade-in-up">
        <h1 className="text-2xl font-semibold tracking-tight text-slate-50">Connected repositories</h1>
        <p className="mt-1 text-sm text-slate-400">
          Connect a GitHub repository to start scanning its dependencies for known vulnerabilities.
        </p>
      </div>

      {isLoadingUser ? (
        <RepositoryListSkeleton />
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

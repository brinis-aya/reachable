import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import ChatPanel from "../components/ChatPanel";
import FixHistoryPanel from "../components/FixHistoryPanel";
import { ShieldIcon, SpinnerIcon } from "../components/Icons";
import ReportPanel from "../components/ReportPanel";
import { TableSkeleton } from "../components/Skeleton";
import VulnerabilityTable from "../components/VulnerabilityTable";
import { useMe } from "../hooks/useAuth";
import { useRepository } from "../hooks/useRepositories";
import { useScans, useTriggerScan, useVulnerabilities } from "../hooks/useScans";
import { ApiError, githubLoginUrl } from "../services/api";
import type { Scan } from "../types/scan";

function ScanStatusLabel({ scan }: { scan: Scan }) {
  if (scan.status === "failed") {
    return <span className="text-red-400">Failed: {scan.error_message}</span>;
  }
  return <span className="capitalize">{scan.status}</span>;
}

function SignedOutNotice() {
  return (
    <div className="rounded-xl border border-dashed border-white/10 bg-ink-900/60 p-10 text-center">
      <p className="text-sm text-slate-300">Your session expired. Please sign in again.</p>
      <a
        href={githubLoginUrl()}
        className="mt-4 inline-block rounded-md bg-gradient-to-br from-brand-500 to-brand-700 px-4 py-2 text-sm font-medium text-white shadow-lg shadow-brand-600/30 hover:brightness-110"
      >
        Connect GitHub
      </a>
    </div>
  );
}

export default function RepositoryDetail() {
  const { id } = useParams<{ id: string }>();
  const repositoryId = Number(id);

  const { data: user, isLoading: isLoadingUser } = useMe();
  const isAuthed = !!user;

  const { data: repository, isError: isRepositoryError } = useRepository(repositoryId, isAuthed);
  const { data: scans, isError: isScansError } = useScans(repositoryId, isAuthed);
  const triggerScan = useTriggerScan(repositoryId);

  const [selectedScanId, setSelectedScanId] = useState<number | null>(null);
  const [chatCollapsed, setChatCollapsed] = useState(false);

  const latestScan = scans && scans.length > 0 ? scans[0] : null;
  const activeScanId = selectedScanId ?? latestScan?.id ?? null;

  useEffect(() => {
    if (latestScan && selectedScanId === null) {
      setSelectedScanId(latestScan.id);
    }
    // Only re-run when the latest scan identity changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [latestScan?.id]);

  const { data: vulnerabilities, isLoading: isLoadingVulns } = useVulnerabilities(
    isAuthed && activeScanId !== null && scans?.find((s) => s.id === activeScanId)?.status === "completed"
      ? activeScanId
      : null,
  );

  const activeScan = scans?.find((s) => s.id === activeScanId) ?? null;
  const showChat = isAuthed && activeScan?.status === "completed" && !isLoadingVulns;

  if (!isLoadingUser && isAuthed && isRepositoryError) {
    return (
      <div className="space-y-6">
        <Link to="/" className="text-sm text-slate-400 hover:text-slate-200">
          &larr; Back to repositories
        </Link>
        <div className="rounded-xl border border-dashed border-white/10 bg-ink-900/60 p-10 text-center">
          <p className="text-sm text-slate-400">
            This repository wasn't found, or isn't connected to your account.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className={`space-y-6 transition-[padding] ${showChat && !chatCollapsed ? "lg:pr-[25rem]" : showChat ? "lg:pr-10" : ""}`}>
      <div className="animate-fade-in-up">
        <Link to="/" className="text-sm text-slate-400 transition-colors hover:text-slate-200">
          &larr; Back to repositories
        </Link>
        <div className="mt-2 flex items-center justify-between">
          <h1 className="text-2xl font-semibold tracking-tight text-slate-50">
            {isLoadingUser ? "Loading..." : isAuthed ? repository ? `${repository.owner}/${repository.name}` : "..." : "Repository"}
          </h1>
          {isAuthed && (
            <button
              type="button"
              onClick={() => triggerScan.mutate()}
              disabled={triggerScan.isPending}
              className="inline-flex items-center gap-2 rounded-lg bg-gradient-to-br from-brand-500 to-brand-700 px-4 py-2 text-sm font-medium text-white shadow-lg shadow-brand-600/30 transition-all hover:shadow-brand-600/50 hover:brightness-110 disabled:opacity-60"
            >
              {triggerScan.isPending ? (
                <>
                  <SpinnerIcon className="h-4 w-4" />
                  Scanning...
                </>
              ) : (
                <>
                  <ShieldIcon className="h-4 w-4" />
                  Scan now
                </>
              )}
            </button>
          )}
        </div>
        {triggerScan.isError && (
          <p className="mt-2 text-sm text-red-400">
            {triggerScan.error instanceof ApiError
              ? `Scan could not be started (${triggerScan.error.status}).`
              : "Scan could not be started."}
          </p>
        )}
      </div>

      {isLoadingUser ? null : !isAuthed ? (
        <SignedOutNotice />
      ) : isScansError ? (
        <div className="rounded-xl border border-red-500/20 bg-red-500/5 p-6 text-center">
          <p className="text-sm text-red-300">Could not load scan history. Try refreshing the page.</p>
        </div>
      ) : (
        <>
          {scans && scans.length > 0 && (
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Scans</span>
              {scans.map((scan) => (
                <button
                  key={scan.id}
                  type="button"
                  onClick={() => setSelectedScanId(scan.id)}
                  className={`rounded-full border px-2.5 py-1 text-xs transition-all ${
                    scan.id === activeScanId
                      ? "border-brand-500 bg-brand-500/20 text-brand-200 shadow-sm shadow-brand-500/30"
                      : "border-white/10 text-slate-400 hover:border-white/20 hover:text-slate-200"
                  }`}
                >
                  #{scan.id} &middot; <ScanStatusLabel scan={scan} />
                </button>
              ))}
            </div>
          )}

          {!scans || scans.length === 0 ? (
            <div className="animate-fade-in-up flex flex-col items-center gap-2 rounded-xl border border-dashed border-white/10 bg-ink-900/60 p-10 text-center">
              <ShieldIcon className="h-6 w-6 text-slate-600" />
              <p className="text-sm text-slate-400">No scans yet. Click "Scan now" to check this repo's dependencies.</p>
            </div>
          ) : activeScan?.status === "failed" ? (
            <div className="rounded-xl border border-red-500/20 bg-red-500/5 p-6">
              <p className="text-sm text-red-300">Scan failed: {activeScan.error_message}</p>
            </div>
          ) : activeScan?.status !== "completed" ? (
            <div className="flex items-center gap-2 rounded-xl border border-white/5 bg-ink-850/80 p-6 text-sm text-slate-400">
              <SpinnerIcon className="h-4 w-4 text-brand-400" />
              Scan in progress...
            </div>
          ) : isLoadingVulns ? (
            <TableSkeleton />
          ) : (
            <div className="space-y-4">
              <VulnerabilityTable
                vulnerabilities={vulnerabilities ?? []}
                repositoryOwner={repository?.owner}
                repositoryName={repository?.name}
              />
              {activeScan && (
                <div className="flex flex-wrap gap-3">
                  <ReportPanel scanId={activeScan.id} />
                </div>
              )}
            </div>
          )}

          <FixHistoryPanel repositoryId={repositoryId} />
        </>
      )}

      {showChat && activeScan && (
        <ChatPanel scanId={activeScan.id} collapsed={chatCollapsed} onCollapsedChange={setChatCollapsed} />
      )}
    </div>
  );
}

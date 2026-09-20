import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import FixHistoryPanel from "../components/FixHistoryPanel";
import ReportPanel from "../components/ReportPanel";
import VulnerabilityTable from "../components/VulnerabilityTable";
import { useMe } from "../hooks/useAuth";
import { useRepository } from "../hooks/useRepositories";
import { useScans, useTriggerScan, useVulnerabilities } from "../hooks/useScans";
import { ApiError, githubLoginUrl } from "../services/api";
import type { Scan } from "../types/scan";

function ScanStatusLabel({ scan }: { scan: Scan }) {
  if (scan.status === "failed") {
    return <span className="text-red-600">Failed: {scan.error_message}</span>;
  }
  return <span className="capitalize">{scan.status}</span>;
}

function SignedOutNotice() {
  return (
    <div className="rounded-lg border border-dashed border-slate-300 bg-white p-10 text-center">
      <p className="text-sm text-slate-600">Your session expired. Please sign in again.</p>
      <a
        href={githubLoginUrl()}
        className="mt-4 inline-block rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-700"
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

  if (!isLoadingUser && isAuthed && isRepositoryError) {
    return (
      <div className="space-y-6">
        <Link to="/" className="text-sm text-slate-500 hover:text-slate-700">
          &larr; Back to repositories
        </Link>
        <div className="rounded-lg border border-dashed border-slate-300 bg-white p-10 text-center">
          <p className="text-sm text-slate-500">
            This repository wasn't found, or isn't connected to your account.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <Link to="/" className="text-sm text-slate-500 hover:text-slate-700">
          &larr; Back to repositories
        </Link>
        <div className="mt-2 flex items-center justify-between">
          <h1 className="text-2xl font-semibold text-slate-900">
            {isLoadingUser ? "Loading..." : isAuthed ? repository ? `${repository.owner}/${repository.name}` : "..." : "Repository"}
          </h1>
          {isAuthed && (
            <button
              type="button"
              onClick={() => triggerScan.mutate()}
              disabled={triggerScan.isPending}
              className="rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-700 disabled:opacity-50"
            >
              {triggerScan.isPending ? "Scanning..." : "Scan now"}
            </button>
          )}
        </div>
        {triggerScan.isError && (
          <p className="mt-2 text-sm text-red-600">
            {triggerScan.error instanceof ApiError
              ? `Scan could not be started (${triggerScan.error.status}).`
              : "Scan could not be started."}
          </p>
        )}
      </div>

      {isLoadingUser ? null : !isAuthed ? (
        <SignedOutNotice />
      ) : isScansError ? (
        <div className="rounded-lg border border-red-200 bg-red-50 p-6 text-center">
          <p className="text-sm text-red-700">Could not load scan history. Try refreshing the page.</p>
        </div>
      ) : (
        <>
          {scans && scans.length > 0 && (
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs uppercase text-slate-400">Scans:</span>
              {scans.map((scan) => (
                <button
                  key={scan.id}
                  type="button"
                  onClick={() => setSelectedScanId(scan.id)}
                  className={`rounded-md border px-2 py-1 text-xs ${
                    scan.id === activeScanId
                      ? "border-slate-900 bg-slate-900 text-white"
                      : "border-slate-200 text-slate-600 hover:border-slate-400"
                  }`}
                >
                  #{scan.id} &middot; <ScanStatusLabel scan={scan} />
                </button>
              ))}
            </div>
          )}

          {!scans || scans.length === 0 ? (
            <div className="rounded-lg border border-dashed border-slate-300 bg-white p-10 text-center">
              <p className="text-sm text-slate-500">No scans yet. Click "Scan now" to check this repo's dependencies.</p>
            </div>
          ) : activeScan?.status === "failed" ? (
            <div className="rounded-lg border border-red-200 bg-red-50 p-6">
              <p className="text-sm text-red-700">Scan failed: {activeScan.error_message}</p>
            </div>
          ) : activeScan?.status !== "completed" ? (
            <p className="text-sm text-slate-500">Scan in progress...</p>
          ) : isLoadingVulns ? (
            <p className="text-sm text-slate-500">Loading vulnerabilities...</p>
          ) : (
            <div className="space-y-4">
              <VulnerabilityTable
                vulnerabilities={vulnerabilities ?? []}
                repositoryOwner={repository?.owner}
                repositoryName={repository?.name}
              />
              {activeScan && <ReportPanel scanId={activeScan.id} />}
            </div>
          )}

          <FixHistoryPanel repositoryId={repositoryId} />
        </>
      )}
    </div>
  );
}

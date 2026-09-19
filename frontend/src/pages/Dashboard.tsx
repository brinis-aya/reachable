export default function Dashboard() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Connected repositories</h1>
        <p className="mt-1 text-sm text-slate-500">
          Connect a GitHub repository to start scanning its dependencies for known vulnerabilities.
        </p>
      </div>

      <div className="rounded-lg border border-dashed border-slate-300 bg-white p-10 text-center">
        <p className="text-sm text-slate-500">
          No repositories connected yet. GitHub connection is not wired up yet (milestone M1).
        </p>
      </div>
    </div>
  );
}

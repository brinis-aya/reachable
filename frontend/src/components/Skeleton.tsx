export function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`skeleton rounded ${className}`} />;
}

export function RepositoryListSkeleton() {
  return (
    <div className="stagger space-y-3">
      {[0, 1, 2].map((i) => (
        <div key={i} className="flex items-center justify-between rounded-xl border border-white/5 bg-ink-850/80 p-4">
          <div className="space-y-2">
            <Skeleton className="h-4 w-48" />
            <Skeleton className="h-3 w-24" />
          </div>
          <Skeleton className="h-6 w-20" />
        </div>
      ))}
    </div>
  );
}

export function TableSkeleton() {
  return (
    <div className="stagger space-y-2 rounded-xl border border-white/5 bg-ink-850/80 p-4">
      {[0, 1, 2, 3].map((i) => (
        <div key={i} className="flex items-center gap-4 py-2">
          <Skeleton className="h-4 w-32" />
          <Skeleton className="h-4 w-56" />
          <Skeleton className="h-4 w-16" />
          <Skeleton className="h-4 w-16" />
        </div>
      ))}
    </div>
  );
}

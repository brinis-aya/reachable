import { Link, Outlet } from "react-router-dom";

import { ShieldCheckIcon } from "./Icons";
import { useLogout, useMe } from "../hooks/useAuth";
import { useHealth } from "../hooks/useHealth";

function BackendStatus() {
  const { data, isLoading, isError } = useHealth();

  let label = "Checking backend...";
  let color = "bg-slate-300";
  if (!isLoading) {
    if (isError || data?.status !== "ok") {
      label = "Backend unreachable";
      color = "bg-red-500";
    } else {
      label = "Connected";
      color = "bg-emerald-500";
    }
  }

  return (
    <div className="flex items-center gap-1.5 text-xs text-slate-400">
      <span className={`h-1.5 w-1.5 rounded-full ${color}`} />
      {label}
    </div>
  );
}

function UserMenu() {
  const { data: user } = useMe();
  const logout = useLogout();

  if (!user) {
    return null;
  }

  return (
    <>
      <div className="flex items-center gap-3 text-sm text-slate-600">
        {user.avatar_url && (
          <img src={user.avatar_url} alt="" className="h-7 w-7 rounded-full ring-2 ring-white" />
        )}
        <span className="font-medium text-slate-700">{user.github_login}</span>
        <button
          type="button"
          onClick={() => logout()}
          className="text-slate-400 transition-colors hover:text-slate-700"
        >
          Sign out
        </button>
      </div>
      <div className="h-4 w-px bg-slate-200" />
    </>
  );
}

export default function Layout() {
  return (
    <div className="min-h-screen bg-gradient-to-b from-brand-50/40 via-slate-50 to-slate-50">
      <header className="sticky top-0 z-10 border-b border-slate-200/80 bg-white/80 backdrop-blur-sm">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-3.5">
          <Link to="/" className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-brand-500 to-brand-700 text-white shadow-sm shadow-brand-500/30">
              <ShieldCheckIcon className="h-4 w-4" />
            </span>
            <span className="text-lg font-semibold tracking-tight text-slate-900">Reachable</span>
          </Link>
          <div className="flex items-center gap-5">
            <UserMenu />
            <BackendStatus />
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-6 py-8">
        <Outlet />
      </main>
    </div>
  );
}

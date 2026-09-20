import { Link, Outlet } from "react-router-dom";

import { ShieldCheckIcon } from "./Icons";
import { useLogout, useMe } from "../hooks/useAuth";
import { useHealth } from "../hooks/useHealth";

function BackendStatus() {
  const { data, isLoading, isError } = useHealth();

  let label = "Checking backend...";
  let color = "bg-slate-500";
  let ping = false;
  if (!isLoading) {
    if (isError || data?.status !== "ok") {
      label = "Backend unreachable";
      color = "bg-red-500";
    } else {
      label = "Connected";
      color = "bg-emerald-400";
      ping = true;
    }
  }

  return (
    <div className="flex items-center gap-1.5 text-xs text-slate-400">
      <span className="relative flex h-1.5 w-1.5">
        {ping && <span className="absolute inline-flex h-full w-full animate-ping-slow rounded-full bg-emerald-400" />}
        <span className={`relative inline-flex h-1.5 w-1.5 rounded-full ${color}`} />
      </span>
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
      <div className="flex items-center gap-3 text-sm text-slate-300">
        {user.avatar_url && (
          <img src={user.avatar_url} alt="" className="h-7 w-7 rounded-full ring-2 ring-brand-500/40" />
        )}
        <span className="font-medium text-slate-200">{user.github_login}</span>
        <button
          type="button"
          onClick={() => logout()}
          className="text-slate-500 transition-colors hover:text-slate-200"
        >
          Sign out
        </button>
      </div>
      <div className="h-4 w-px bg-slate-700" />
    </>
  );
}

export default function Layout() {
  return (
    <div className="relative min-h-screen overflow-x-hidden bg-ink-950">
      {/* Animated aurora backdrop */}
      <div className="pointer-events-none fixed inset-0 overflow-hidden">
        <div className="absolute -top-40 left-1/4 h-96 w-96 animate-float rounded-full bg-brand-600/20 blur-[100px]" />
        <div
          className="absolute -top-20 right-1/4 h-80 w-80 animate-float rounded-full bg-fuchsia-600/10 blur-[100px]"
          style={{ animationDelay: "-3s" }}
        />
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,transparent_0%,var(--color-ink-950)_70%)]" />
      </div>

      <header className="sticky top-0 z-10 border-b border-white/5 bg-ink-950/70 backdrop-blur-md">
        <div className="relative mx-auto flex max-w-6xl items-center justify-between px-6 py-3.5">
          <Link to="/" className="group flex items-center gap-2">
            <span className="relative flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-brand-400 to-brand-700 text-white shadow-lg shadow-brand-600/40 transition-transform group-hover:scale-105">
              <ShieldCheckIcon className="h-4 w-4" />
              <span className="absolute inset-0 rounded-lg bg-brand-500/40 blur-md transition-opacity group-hover:opacity-70" />
            </span>
            <span className="text-lg font-semibold tracking-tight text-slate-50">Reachable</span>
          </Link>
          <div className="flex items-center gap-5">
            <UserMenu />
            <BackendStatus />
          </div>
        </div>
      </header>
      <main className="relative mx-auto max-w-6xl px-6 py-8">
        <Outlet />
      </main>
    </div>
  );
}

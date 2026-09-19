import { Outlet } from "react-router-dom";

import { useMe, useLogout } from "../hooks/useAuth";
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
      label = `Backend connected (${data.environment})`;
      color = "bg-emerald-500";
    }
  }

  return (
    <div className="flex items-center gap-2 text-sm text-slate-500">
      <span className={`h-2 w-2 rounded-full ${color}`} />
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
    <div className="flex items-center gap-3 text-sm text-slate-600">
      {user.avatar_url && <img src={user.avatar_url} alt="" className="h-6 w-6 rounded-full" />}
      <span>{user.github_login}</span>
      <button type="button" onClick={() => logout()} className="text-slate-400 hover:text-slate-700">
        Sign out
      </button>
    </div>
  );
}

export default function Layout() {
  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
          <span className="text-lg font-semibold text-slate-900">Reachable</span>
          <div className="flex items-center gap-6">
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

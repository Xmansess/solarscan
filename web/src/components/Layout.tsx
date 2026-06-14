import { ReactNode } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../auth";

export default function Layout({ children }: { children: ReactNode }) {
  const { email, role, logout } = useAuth();
  return (
    <div className="min-h-full flex flex-col">
      <header className="bg-brand text-white shadow">
        <div className="max-w-7xl mx-auto px-4 h-14 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2 font-semibold tracking-tight">
            <span className="text-yellow-300">◫</span> SolarScan
            <span className="text-brand-light/80 font-normal text-sm">Supervisor Console</span>
          </Link>
          <div className="flex items-center gap-3 text-sm">
            <span className="text-brand-light">
              {email} · <span className="uppercase text-xs tracking-wide">{role}</span>
            </span>
            <button
              onClick={logout}
              className="rounded bg-white/15 hover:bg-white/25 px-3 py-1 transition"
            >
              Sign out
            </button>
          </div>
        </div>
      </header>
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 py-6">{children}</main>
      <footer className="text-center text-xs text-slate-400 py-3">
        SolarScan v1.0 — Areg.AI
      </footer>
    </div>
  );
}

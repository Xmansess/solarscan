import { FormEvent, useState } from "react";
import { ApiError } from "../api";
import { Role, useAuth } from "../auth";

const ROLES: Role[] = ["admin", "site_lead", "technician", "viewer"];

export default function Login() {
  const { login } = useAuth();
  const [email, setEmail] = useState("admin@example.com");
  const [role, setRole] = useState<Role>("admin");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(email, role);
    } catch (err) {
      setError(err instanceof ApiError ? err.body : String(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-full grid place-items-center bg-slate-100 p-4">
      <form
        onSubmit={submit}
        className="bg-white rounded-xl shadow-lg w-full max-w-sm p-8 space-y-5"
      >
        <div className="text-center">
          <div className="text-3xl text-brand font-bold">
            <span className="text-yellow-400">◫</span> SolarScan
          </div>
          <p className="text-slate-500 text-sm mt-1">Supervisor Console</p>
        </div>
        <label className="block text-sm">
          <span className="text-slate-600">Email</span>
          <input
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 focus:ring-2 focus:ring-brand outline-none"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            type="email"
            required
          />
        </label>
        <label className="block text-sm">
          <span className="text-slate-600">Role (dev sign-in)</span>
          <select
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 bg-white"
            value={role}
            onChange={(e) => setRole(e.target.value as Role)}
          >
            {ROLES.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
        </label>
        {error && <p className="text-red-600 text-sm">{error}</p>}
        <button
          disabled={busy}
          className="w-full rounded bg-brand text-white py-2 font-medium hover:bg-brand/90 disabled:opacity-50 transition"
        >
          {busy ? "Signing in…" : "Sign in"}
        </button>
        <p className="text-xs text-slate-400 text-center">
          Stub auth (dev). Pluggable OIDC in production.
        </p>
      </form>
    </div>
  );
}

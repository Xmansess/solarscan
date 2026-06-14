import { FormEvent, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, Plant, Stats } from "../api";
import { useAuth } from "../auth";

function ProgressBar({ value, total }: { value: number; total: number }) {
  const pct = total > 0 ? Math.min(100, Math.round((value / total) * 100)) : 0;
  return (
    <div className="w-full">
      <div className="h-2.5 bg-slate-200 rounded-full overflow-hidden">
        <div
          className="h-full bg-emerald-500 rounded-full transition-all"
          style={{ width: `${pct}%` }}
        />
      </div>
      <div className="text-xs text-slate-500 mt-1">
        {value.toLocaleString()} / {total.toLocaleString()} ({pct}%)
      </div>
    </div>
  );
}

export default function Plants() {
  const { role } = useAuth();
  const [plants, setPlants] = useState<Plant[]>([]);
  const [stats, setStats] = useState<Record<string, Stats>>({});
  const [loading, setLoading] = useState(true);
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    try {
      const ps = await api.get<Plant[]>("/plants");
      setPlants(ps);
      const entries = await Promise.all(
        ps.map(async (p) => {
          try {
            return [p.id, await api.get<Stats>(`/plants/${p.id}/stats`)] as const;
          } catch {
            return [p.id, null] as const;
          }
        }),
      );
      setStats(Object.fromEntries(entries.filter(([, s]) => s)) as Record<string, Stats>);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function create(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await api.post("/plants", { name, code });
      setName("");
      setCode("");
      load();
    } catch (err) {
      setError(String(err));
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Plants</h1>
      </div>

      {role === "admin" && (
        <form
          onSubmit={create}
          className="bg-white rounded-lg shadow-sm p-4 flex flex-wrap items-end gap-3"
        >
          <label className="text-sm">
            <span className="text-slate-600">Name</span>
            <input
              className="mt-1 block rounded border border-slate-300 px-3 py-1.5"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />
          </label>
          <label className="text-sm">
            <span className="text-slate-600">Code</span>
            <input
              className="mt-1 block rounded border border-slate-300 px-3 py-1.5"
              value={code}
              onChange={(e) => setCode(e.target.value)}
              pattern="[A-Za-z0-9_-]+"
              required
            />
          </label>
          <button className="rounded bg-brand text-white px-4 py-1.5 text-sm hover:bg-brand/90">
            Create plant
          </button>
          {error && <span className="text-red-600 text-sm">{error}</span>}
        </form>
      )}

      {loading ? (
        <p className="text-slate-500">Loading…</p>
      ) : plants.length === 0 ? (
        <p className="text-slate-500">No plants yet.</p>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {plants.map((p) => {
            const s = stats[p.id];
            return (
              <Link
                key={p.id}
                to={`/plants/${p.id}`}
                className="bg-white rounded-lg shadow-sm p-4 hover:shadow-md transition block"
              >
                <div className="flex items-baseline justify-between">
                  <h2 className="font-semibold">{p.name}</h2>
                  <span className="text-xs text-slate-400 font-mono">{p.code}</span>
                </div>
                <div className="mt-3">
                  <ProgressBar value={s?.scanned ?? 0} total={s?.expected ?? 0} />
                </div>
                <div className="mt-3 flex gap-4 text-sm">
                  <span className="text-slate-500">
                    Anomalies: <b className="text-slate-700">{s?.open_anomalies ?? 0}</b>
                  </span>
                  {(s?.open_errors ?? 0) > 0 && (
                    <span className="text-red-600 font-medium">{s?.open_errors} errors</span>
                  )}
                </div>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}

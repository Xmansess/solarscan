import { useEffect, useState } from "react";
import { Anomaly, api } from "../../api";
import { useAuth } from "../../auth";
import { PanelProps } from "../PlantDetail";

const SEV_STYLES: Record<string, string> = {
  error: "bg-red-100 text-red-700",
  warning: "bg-amber-100 text-amber-700",
  info: "bg-sky-100 text-sky-700",
};

export default function Anomalies({ plantId, refresh }: PanelProps) {
  const { role } = useAuth();
  const canResolve = role === "admin" || role === "site_lead";
  const [items, setItems] = useState<Anomaly[]>([]);
  const [status, setStatus] = useState("open");
  const [severity, setSeverity] = useState("");
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    const q = new URLSearchParams({ limit: "500" });
    if (status) q.set("status", status);
    if (severity) q.set("severity", severity);
    try {
      setItems(await api.get<Anomaly[]>(`/plants/${plantId}/anomalies?${q}`));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status, severity]);

  async function resolve(a: Anomaly, st: "resolved" | "accepted") {
    await api.patch(`/plants/${plantId}/anomalies/${a.id}`, {
      status: st,
      resolution_note: st === "accepted" ? "accepted by supervisor" : "resolved in field",
    });
    load();
    refresh();
  }

  return (
    <div className="space-y-3">
      <div className="flex gap-3 items-end">
        <label className="text-sm">
          <span className="text-slate-600">Status</span>
          <select
            className="mt-1 block rounded border border-slate-300 px-2 py-1 bg-white"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="">all</option>
            <option value="open">open</option>
            <option value="resolved">resolved</option>
            <option value="accepted">accepted</option>
          </select>
        </label>
        <label className="text-sm">
          <span className="text-slate-600">Severity</span>
          <select
            className="mt-1 block rounded border border-slate-300 px-2 py-1 bg-white"
            value={severity}
            onChange={(e) => setSeverity(e.target.value)}
          >
            <option value="">all</option>
            <option value="error">error</option>
            <option value="warning">warning</option>
            <option value="info">info</option>
          </select>
        </label>
      </div>

      <div className="bg-white rounded-lg shadow-sm overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-slate-500 text-left">
            <tr>
              <th className="px-3 py-2">Type</th>
              <th className="px-3 py-2">Severity</th>
              <th className="px-3 py-2">Status</th>
              <th className="px-3 py-2">Detail</th>
              {canResolve && <th className="px-3 py-2 text-right">Actions</th>}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {loading ? (
              <tr>
                <td className="px-3 py-4 text-slate-400" colSpan={5}>
                  Loading…
                </td>
              </tr>
            ) : items.length === 0 ? (
              <tr>
                <td className="px-3 py-4 text-slate-400" colSpan={5}>
                  No anomalies.
                </td>
              </tr>
            ) : (
              items.map((a) => (
                <tr key={a.id}>
                  <td className="px-3 py-2 font-mono text-xs">{a.type}</td>
                  <td className="px-3 py-2">
                    <span className={`rounded px-2 py-0.5 text-xs ${SEV_STYLES[a.severity]}`}>
                      {a.severity}
                    </span>
                  </td>
                  <td className="px-3 py-2 text-slate-500">{a.status}</td>
                  <td className="px-3 py-2 text-slate-500 font-mono text-xs max-w-xs truncate">
                    {JSON.stringify(a.detail)}
                  </td>
                  {canResolve && (
                    <td className="px-3 py-2 text-right whitespace-nowrap">
                      {a.status === "open" && (
                        <>
                          <button
                            onClick={() => resolve(a, "resolved")}
                            className="text-emerald-600 hover:underline mr-3"
                          >
                            Resolve
                          </button>
                          <button
                            onClick={() => resolve(a, "accepted")}
                            className="text-amber-600 hover:underline"
                          >
                            Accept
                          </button>
                        </>
                      )}
                    </td>
                  )}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

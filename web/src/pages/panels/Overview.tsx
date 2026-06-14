import maplibregl from "maplibre-gl";
import { useEffect, useRef, useState } from "react";
import { api, ApiError, Plant } from "../../api";
import { useAuth } from "../../auth";
import { PanelProps } from "../PlantDetail";

function Kpi({ label, value, accent }: { label: string; value: string | number; accent?: string }) {
  return (
    <div className="bg-white rounded-lg shadow-sm p-4">
      <div className="text-xs uppercase tracking-wide text-slate-400">{label}</div>
      <div className={`text-2xl font-semibold mt-1 ${accent ?? "text-slate-800"}`}>{value}</div>
    </div>
  );
}

function PlantMap({ plant }: { plant: Plant }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!ref.current || plant.latitude == null || plant.longitude == null) return;
    const map = new maplibregl.Map({
      container: ref.current,
      // Empty style renders offline (no external tiles); the plant marker is plotted on top.
      style: {
        version: 8,
        sources: {},
        layers: [{ id: "bg", type: "background", paint: { "background-color": "#0b2942" } }],
      },
      center: [plant.longitude, plant.latitude],
      zoom: 14,
      attributionControl: false,
    });
    new maplibregl.Marker({ color: "#facc15" })
      .setLngLat([plant.longitude, plant.latitude])
      .addTo(map);
    return () => map.remove();
  }, [plant]);

  if (plant.latitude == null || plant.longitude == null) {
    return (
      <div className="bg-white rounded-lg shadow-sm p-4 text-sm text-slate-500">
        No GPS location set for this plant. (MapLibre tracker polygons require imported layout
        geometry — a future enhancement.)
      </div>
    );
  }
  return <div ref={ref} className="h-64 rounded-lg shadow-sm overflow-hidden" />;
}

export default function Overview({ plantId, stats, refresh, plant }: PanelProps & { plant: Plant | null }) {
  const { role } = useAuth();
  const canSign = role === "admin" || role === "site_lead";
  const [msg, setMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const pct =
    stats && stats.expected > 0 ? Math.round((stats.scanned / stats.expected) * 100) : 0;

  async function recompute() {
    setBusy(true);
    setMsg(null);
    try {
      const r = await api.post<{ created: number }>(`/plants/${plantId}/anomalies/recompute`);
      setMsg(`Recomputed: ${r.created} anomalies flagged.`);
      refresh();
    } catch (e) {
      setMsg(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function signoff() {
    setBusy(true);
    setMsg(null);
    try {
      await api.post(`/plants/${plantId}/signoff`, { scope: "plant" });
      setMsg("✓ Plant signed off.");
      refresh();
    } catch (e) {
      setMsg(e instanceof ApiError && e.status === 409 ? `Blocked — ${e.body}` : String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-4">
      <div className="grid gap-4 grid-cols-2 lg:grid-cols-4">
        <Kpi label="Scanned" value={(stats?.scanned ?? 0).toLocaleString()} />
        <Kpi label="Expected" value={(stats?.expected ?? 0).toLocaleString()} />
        <Kpi label="Complete" value={`${pct}%`} accent="text-emerald-600" />
        <Kpi
          label="Open errors"
          value={stats?.open_errors ?? 0}
          accent={(stats?.open_errors ?? 0) > 0 ? "text-red-600" : "text-emerald-600"}
        />
      </div>

      {plant && <PlantMap plant={plant} />}

      {canSign && (
        <div className="bg-white rounded-lg shadow-sm p-4 flex flex-wrap items-center gap-3">
          <button
            onClick={recompute}
            disabled={busy}
            className="rounded border border-slate-300 px-4 py-1.5 text-sm hover:bg-slate-50 disabled:opacity-50"
          >
            Recompute anomalies
          </button>
          <button
            onClick={signoff}
            disabled={busy}
            className="rounded bg-brand text-white px-4 py-1.5 text-sm hover:bg-brand/90 disabled:opacity-50"
          >
            Sign off plant
          </button>
          {msg && <span className="text-sm text-slate-600">{msg}</span>}
        </div>
      )}
    </div>
  );
}

import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, Plant, Stats } from "../api";
import Anomalies from "./panels/Anomalies";
import Config from "./panels/Config";
import Exports from "./panels/Exports";
import LiveFeed from "./panels/LiveFeed";
import Manifests from "./panels/Manifests";
import Overview from "./panels/Overview";

const TABS = ["Overview", "Anomalies", "Live feed", "Manifests", "Exports", "Config"] as const;
type Tab = (typeof TABS)[number];

export interface PanelProps {
  plantId: string;
  stats: Stats | null;
  refresh: () => void;
}

export default function PlantDetail() {
  const { plantId = "" } = useParams();
  const [plant, setPlant] = useState<Plant | null>(null);
  const [stats, setStats] = useState<Stats | null>(null);
  const [tab, setTab] = useState<Tab>("Overview");

  const refresh = useCallback(() => {
    api.get<Stats>(`/plants/${plantId}/stats`).then(setStats).catch(() => {});
  }, [plantId]);

  useEffect(() => {
    api.get<Plant>(`/plants/${plantId}`).then(setPlant).catch(() => {});
    refresh();
  }, [plantId, refresh]);

  const props: PanelProps = { plantId, stats, refresh };

  return (
    <div className="space-y-4">
      <Link to="/" className="text-sm text-brand hover:underline">
        ← All plants
      </Link>
      <div className="flex items-baseline gap-3">
        <h1 className="text-xl font-semibold">{plant?.name ?? "…"}</h1>
        <span className="text-sm text-slate-400 font-mono">{plant?.code}</span>
      </div>

      <nav className="flex gap-1 border-b border-slate-200 overflow-x-auto">
        {TABS.map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`px-4 py-2 text-sm font-medium border-b-2 -mb-px transition ${
              tab === t
                ? "border-brand text-brand"
                : "border-transparent text-slate-500 hover:text-slate-700"
            }`}
          >
            {t}
          </button>
        ))}
      </nav>

      <div>
        {tab === "Overview" && <Overview {...props} plant={plant} />}
        {tab === "Anomalies" && <Anomalies {...props} />}
        {tab === "Live feed" && <LiveFeed {...props} />}
        {tab === "Manifests" && <Manifests {...props} />}
        {tab === "Exports" && <Exports {...props} />}
        {tab === "Config" && <Config {...props} />}
      </div>
    </div>
  );
}

import { useState } from "react";
import { getToken } from "../../api";
import { PanelProps } from "../PlantDetail";

async function downloadPath(path: string, filename: string) {
  const res = await fetch(path, { headers: { Authorization: `Bearer ${getToken()}` } });
  if (!res.ok) {
    alert(await res.text());
    return;
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export default function Exports({ plantId }: PanelProps) {
  const [manifest, setManifest] = useState<string | null>(null);
  const base = `/api/plants/${plantId}/export`;
  const btn = "rounded border border-slate-300 px-4 py-2 text-sm hover:bg-slate-50 text-left";

  async function viewManifest() {
    const res = await fetch(`${base}?manifest=true`, {
      headers: { Authorization: `Bearer ${getToken()}` },
    });
    setManifest(JSON.stringify(await res.json(), null, 2));
  }

  return (
    <div className="space-y-4">
      <div className="bg-white rounded-lg shadow-sm p-4">
        <h3 className="font-medium mb-3">Client deliverables</h3>
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          <button className={btn} onClick={() => downloadPath(`${base}?format=block`, "block.csv")}>
            Block layout — CSV
          </button>
          <button className={btn} onClick={() => downloadPath(`${base}?format=flat`, "flat.csv")}>
            Flat tabular — CSV
          </button>
          <button
            className={btn}
            onClick={() => downloadPath(`${base}?format=block&filetype=xlsx`, "block.xlsx")}
          >
            Block layout — XLSX
          </button>
          <button
            className={btn}
            onClick={() => downloadPath(`${base}?format=flat&filetype=xlsx`, "flat.xlsx")}
          >
            Flat tabular — XLSX
          </button>
          <button
            className={btn}
            onClick={() => downloadPath(`/api/plants/${plantId}/export/anomalies`, "anomalies.csv")}
          >
            Anomalies — CSV
          </button>
          <button className={btn} onClick={viewManifest}>
            View export manifest (JSON)
          </button>
        </div>
      </div>
      {manifest && (
        <pre className="bg-slate-900 text-slate-100 rounded-lg p-4 text-xs overflow-x-auto">
          {manifest}
        </pre>
      )}
    </div>
  );
}

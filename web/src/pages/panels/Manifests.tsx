import { FormEvent, useEffect, useState } from "react";
import { api, Manifest } from "../../api";
import { useAuth } from "../../auth";
import { PanelProps } from "../PlantDetail";

export default function Manifests({ plantId }: PanelProps) {
  const { role } = useAuth();
  const canAdd = role === "admin" || role === "site_lead";
  const [items, setItems] = useState<Manifest[]>([]);
  const [pallet, setPallet] = useState("");
  const [serials, setSerials] = useState("");

  async function load() {
    setItems(await api.get<Manifest[]>(`/plants/${plantId}/manifests`));
  }
  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function add(e: FormEvent) {
    e.preventDefault();
    const list = serials
      .split(/[\s,]+/)
      .map((s) => s.trim())
      .filter(Boolean);
    await api.post(`/plants/${plantId}/manifests`, {
      pallet_code: pallet || null,
      serials: list,
    });
    setPallet("");
    setSerials("");
    load();
  }

  return (
    <div className="space-y-4">
      {canAdd && (
        <form onSubmit={add} className="bg-white rounded-lg shadow-sm p-4 space-y-3">
          <div className="flex gap-3">
            <label className="text-sm">
              <span className="text-slate-600">Pallet code</span>
              <input
                className="mt-1 block rounded border border-slate-300 px-3 py-1.5"
                value={pallet}
                onChange={(e) => setPallet(e.target.value)}
              />
            </label>
          </div>
          <label className="text-sm block">
            <span className="text-slate-600">Serials (comma or whitespace separated)</span>
            <textarea
              className="mt-1 block w-full rounded border border-slate-300 px-3 py-1.5 font-mono text-xs"
              rows={3}
              value={serials}
              onChange={(e) => setSerials(e.target.value)}
              required
            />
          </label>
          <button className="rounded bg-brand text-white px-4 py-1.5 text-sm hover:bg-brand/90">
            Add manifest
          </button>
        </form>
      )}

      <div className="bg-white rounded-lg shadow-sm overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-slate-500 text-left">
            <tr>
              <th className="px-3 py-2">Pallet</th>
              <th className="px-3 py-2">Manufacturer</th>
              <th className="px-3 py-2">Serials</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {items.length === 0 ? (
              <tr>
                <td colSpan={3} className="px-3 py-4 text-slate-400">
                  No manifests uploaded.
                </td>
              </tr>
            ) : (
              items.map((m) => (
                <tr key={m.id}>
                  <td className="px-3 py-2 font-mono text-xs">{m.pallet_code ?? "—"}</td>
                  <td className="px-3 py-2">{m.manufacturer ?? "—"}</td>
                  <td className="px-3 py-2 text-slate-500">{m.serials.length} serials</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

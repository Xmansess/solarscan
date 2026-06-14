import { FormEvent, useEffect, useState } from "react";
import { api, ApiError, Spec } from "../../api";
import { useAuth } from "../../auth";
import { PanelProps } from "../PlantDetail";

export default function Config({ plantId }: PanelProps) {
  const { role } = useAuth();
  const isAdmin = role === "admin";
  const [current, setCurrent] = useState<Spec | null>(null);
  const [history, setHistory] = useState<Spec[]>([]);
  const [error, setError] = useState<string | null>(null);

  // minimal new-version form
  const [panels, setPanels] = useState(26);
  const [strings, setStrings] = useState(10);
  const [inverters, setInverters] = useState(5);
  const [mfr, setMfr] = useState("Jinko");
  const [model, setModel] = useState("Tiger Neo 605W");
  const [regex, setRegex] = useState("^4623\\d{2}I\\d{7}$");

  async function load() {
    try {
      setCurrent(await api.get<Spec>(`/plants/${plantId}/specification`));
    } catch {
      setCurrent(null);
    }
    try {
      setHistory(await api.get<Spec[]>(`/plants/${plantId}/specifications`));
    } catch {
      setHistory([]);
    }
  }
  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function save(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await api.post(`/plants/${plantId}/specification`, {
        expected_panels_per_string: panels,
        expected_strings_per_inverter: strings,
        expected_inverters: inverters,
        panel_manufacturers: [{ manufacturer: mfr, model, allowed_sn_regex: regex }],
      });
      load();
    } catch (err) {
      setError(err instanceof ApiError ? err.body : String(err));
    }
  }

  return (
    <div className="space-y-4">
      <div className="bg-white rounded-lg shadow-sm p-4">
        <h3 className="font-medium mb-2">Current specification</h3>
        {current ? (
          <div className="text-sm grid grid-cols-2 sm:grid-cols-4 gap-3">
            <Field label="Version" value={`v${current.version}`} />
            <Field label="Panels / string" value={current.expected_panels_per_string} />
            <Field label="Strings / inverter" value={current.expected_strings_per_inverter} />
            <Field label="Inverters" value={current.expected_inverters} />
            <Field label="Expected total" value={current.expected_total_panels.toLocaleString()} />
            <Field label="Manufacturers" value={current.panel_manufacturers.length} />
          </div>
        ) : (
          <p className="text-slate-500 text-sm">No specification set yet.</p>
        )}
      </div>

      {isAdmin && (
        <form onSubmit={save} className="bg-white rounded-lg shadow-sm p-4 space-y-3">
          <h3 className="font-medium">New specification version</h3>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-sm">
            <NumField label="Panels / string (10–40)" value={panels} onChange={setPanels} />
            <NumField label="Strings / inverter" value={strings} onChange={setStrings} />
            <NumField label="Inverters" value={inverters} onChange={setInverters} />
            <TextField label="Manufacturer" value={mfr} onChange={setMfr} />
            <TextField label="Model" value={model} onChange={setModel} />
            <TextField label="Allowed SN regex" value={regex} onChange={setRegex} mono />
          </div>
          {error && <p className="text-red-600 text-sm">{error}</p>}
          <button className="rounded bg-brand text-white px-4 py-1.5 text-sm hover:bg-brand/90">
            Save new version
          </button>
        </form>
      )}

      <div className="bg-white rounded-lg shadow-sm overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-slate-500 text-left">
            <tr>
              <th className="px-3 py-2">Version</th>
              <th className="px-3 py-2">Effective from</th>
              <th className="px-3 py-2">Expected total</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {history.map((s) => (
              <tr key={s.id}>
                <td className="px-3 py-2">v{s.version}</td>
                <td className="px-3 py-2 text-slate-500">
                  {new Date(s.effective_from).toLocaleString()}
                </td>
                <td className="px-3 py-2">{s.expected_total_panels.toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function Field({ label, value }: { label: string; value: string | number }) {
  return (
    <div>
      <div className="text-xs uppercase tracking-wide text-slate-400">{label}</div>
      <div className="font-medium">{value}</div>
    </div>
  );
}

function NumField({
  label,
  value,
  onChange,
}: {
  label: string;
  value: number;
  onChange: (n: number) => void;
}) {
  return (
    <label>
      <span className="text-slate-600">{label}</span>
      <input
        type="number"
        className="mt-1 block w-full rounded border border-slate-300 px-3 py-1.5"
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
      />
    </label>
  );
}

function TextField({
  label,
  value,
  onChange,
  mono,
}: {
  label: string;
  value: string;
  onChange: (s: string) => void;
  mono?: boolean;
}) {
  return (
    <label>
      <span className="text-slate-600">{label}</span>
      <input
        className={`mt-1 block w-full rounded border border-slate-300 px-3 py-1.5 ${
          mono ? "font-mono text-xs" : ""
        }`}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
    </label>
  );
}

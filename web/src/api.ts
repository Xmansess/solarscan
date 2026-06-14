const TOKEN_KEY = "solarscan_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}
export function setToken(token: string | null): void {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export class ApiError extends Error {
  constructor(public status: number, public body: string) {
    super(`HTTP ${status}: ${body}`);
  }
}

async function request<T>(path: string, opts: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = { ...(opts.headers as Record<string, string>) };
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (opts.body && !headers["Content-Type"]) headers["Content-Type"] = "application/json";
  const res = await fetch(`/api${path}`, { ...opts, headers });
  if (!res.ok) throw new ApiError(res.status, await res.text());
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const api = {
  get: <T>(p: string) => request<T>(p),
  post: <T>(p: string, body?: unknown) =>
    request<T>(p, { method: "POST", body: body !== undefined ? JSON.stringify(body) : undefined }),
  patch: <T>(p: string, body?: unknown) =>
    request<T>(p, { method: "PATCH", body: body !== undefined ? JSON.stringify(body) : undefined }),
  del: (p: string) => request<void>(p, { method: "DELETE" }),
};

// --- Types -----------------------------------------------------------------
export interface Plant {
  id: string;
  name: string;
  code: string;
  timezone: string;
  latitude: number | null;
  longitude: number | null;
  naming_convention: Record<string, string>;
  created_at: string;
}

export interface Stats {
  plant_id: string;
  scanned: number;
  expected: number;
  open_anomalies: number;
  open_errors: number;
}

export interface Anomaly {
  id: string;
  plant_id: string;
  scan_id: string | null;
  type: string;
  severity: "info" | "warning" | "error";
  status: "open" | "resolved" | "accepted";
  detail: Record<string, unknown>;
  detected_at: string;
  resolution_note: string | null;
}

export interface Spec {
  id: string;
  version: number;
  effective_from: string;
  expected_panels_per_string: number;
  expected_strings_per_inverter: number;
  expected_inverters: number;
  expected_total_panels: number;
  panel_manufacturers: { manufacturer: string; model: string; allowed_sn_regex: string }[];
}

export interface Manifest {
  id: string;
  pallet_code: string | null;
  manufacturer: string | null;
  model: string | null;
  serials: string[];
  received_at: string | null;
}

export interface SignOff {
  id: string;
  scope: string;
  scope_ref: string | null;
  signed_at: string;
  attestation_hash: string | null;
}

# SolarScan API

Base path: `/api`. Auth: OAuth2 bearer token (JWT). Interactive docs: `/api/docs`
(OpenAPI JSON at `/api/openapi.json`).

## Auth modes
- `stub` (default, dev/test): mint a token with `POST /api/auth/dev-login` `{email, role}`.
- `oidc`: tokens validated against the configured JWKS endpoint (`SOLARSCAN_OIDC_*`).

Roles: `admin`, `site_lead`, `technician`, `viewer`.

## Endpoints implemented in Milestone 1

| Method | Path | Role | Notes |
|--------|------|------|-------|
| POST | `/api/auth/dev-login` | — | Stub-mode token mint (provisions the user) |
| GET | `/api/auth/me` | any | Current principal |
| POST | `/api/plants` | admin | Create plant |
| GET | `/api/plants` | any | List plants |
| GET | `/api/plants/{plant_id}` | any | Get plant |
| PATCH | `/api/plants/{plant_id}` | admin, site_lead | Update plant |
| POST | `/api/plants/{plant_id}/specification` | admin | Create new spec version |
| GET | `/api/plants/{plant_id}/specification` | any | Current spec |
| GET | `/api/plants/{plant_id}/specifications` | any | Version history |
| GET / POST | `/api/plants/{plant_id}/inverters` | any / admin | List / create |
| GET / PATCH / DELETE | `/api/plants/{plant_id}/inverters/{id}` | any / admin / admin | |
| GET / POST | `/api/plants/{plant_id}/strings` | any / admin | List / create |
| GET / PATCH / DELETE | `/api/plants/{plant_id}/strings/{id}` | any / admin / admin | |
| GET / POST | `/api/plants/{plant_id}/positions` | any / admin | List (filter `?string_id=`) / create |
| POST | `/api/plants/{plant_id}/positions/generate` | admin | Auto-create positions 1..N |
| GET / PATCH / DELETE | `/api/plants/{plant_id}/positions/{id}` | any / admin / admin | |
| GET | `/health` | — | Liveness + DB check |

## Scans, anomalies, exceptions, manifests (M2)

| Method | Path | Role | Notes |
|--------|------|------|-------|
| POST | `/api/plants/{id}/scans` | scanner | Single scan; validates V-01..V-07, attaches anomalies |
| POST | `/api/plants/{id}/scans/bulk` | scanner | Offline-sync batch (≤500), idempotent by `client_id` |
| GET | `/api/plants/{id}/scans` | any | Filter `?status=&serial=&inverter=&string=` |
| GET/PATCH/DELETE | `/api/plants/{id}/scans/{scan_id}` | any/scanner/lead | Get / swap / soft-delete |
| GET | `/api/plants/{id}/anomalies` | any | Filter `?status=&severity=&type=` |
| POST | `/api/plants/{id}/anomalies/recompute` | admin/lead | Re-run E-/P- rules (M5) |
| PATCH | `/api/plants/{id}/anomalies/{id}` | admin/lead | Resolve / accept-with-note |
| GET/POST/PATCH | `/api/plants/{id}/exceptions` | any/scanner | Field exception queue |
| GET/POST | `/api/plants/{id}/manifests` | any/lead | Shipment manifests |

## Exports, import, sign-off, live feed (M4 / M5)

| Method | Path | Notes |
|--------|------|-------|
| GET | `/api/plants/{id}/export` | `?format=block\|flat&filetype=csv\|xlsx&scope=&column_style=&omit_missing=&manifest=true` |
| GET | `/api/plants/{id}/export/anomalies` | Anomaly companion CSV (§14.3) |
| POST | `/api/plants/{id}/import` | `?format=block\|flat` multipart file — round-trips core fields (§14.5) |
| POST/GET | `/api/plants/{id}/signoff` | Create (409 if open error anomalies) / history |
| GET | `/api/plants/{id}/stats` | scanned / expected / open anomalies / open errors |
| WS | `/api/plants/{id}/live` | Server pushes `scan` / `anomaly` / `signoff` / `progress` events |

## Demo / scale

Seed a synthetic plant and simulate scans:
```bash
docker compose exec -T backend python scripts/seed_synthetic.py --base http://localhost:8000 \
  --inverters 20 --strings 24 --panels 26   # ~12,480 panels (≈50 MW)
```

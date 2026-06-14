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

## Coming in later milestones
- M2: `POST /api/plants/{id}/scans`, `/scans/bulk`, validation V-01..V-07, `/anomalies`, `/exceptions`.
- M4: `/export`, `/import`, `WS /api/plants/{id}/live`.
- M5: `/signoff`, `/anomalies/recompute`, end-of-string/plant rules.

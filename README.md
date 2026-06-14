# SolarScan

Offline-first capture and validation of PV-module serial numbers at utility-scale solar plants.

- **Backend** — Python 3.12 + FastAPI + async SQLAlchemy 2.x + PostgreSQL 16/PostGIS (REST + WebSocket).
- **Android app** — native Kotlin + Jetpack Compose + Hilt + Room + WorkManager (offline-first field capture). *(Milestone 3)*
- **Web supervisor console** — React 18 + Vite + TypeScript + Tailwind + MapLibre. *(Milestone 4)*

This repository is the implementation of `SolarScan_PRD.md` (the build spec). iOS is explicitly out of scope.

## Quickstart (backend + DB)

Requires Docker with Compose v2.

```bash
docker compose up --build
```

This starts PostgreSQL/PostGIS, applies Alembic migrations, and serves the API at:

- API root: <http://localhost:8000/api>
- Interactive docs (OpenAPI): <http://localhost:8000/api/docs>
- Health check: <http://localhost:8000/health>

### Running the backend tests

```bash
docker compose run --rm backend pytest
# with coverage:
docker compose run --rm backend coverage run -m pytest && docker compose run --rm backend coverage report
```

## Repository layout

```
solarscan/
├── docker-compose.yml
├── backend/            # FastAPI service (Milestones 1, 2, 4-backend, 5)
│   ├── app/
│   │   ├── core/       # config, db, security/auth, logging
│   │   ├── models/     # SQLAlchemy models (full domain schema)
│   │   ├── schemas/    # Pydantic request/response
│   │   ├── services/   # business logic (spec versioning, validation, anomalies, exports)
│   │   ├── api/        # FastAPI routers (mounted under /api)
│   │   ├── ws/         # WebSocket handlers
│   │   └── tests/      # pytest
│   └── alembic/        # migrations
├── android/            # native Android app (Milestone 3)
├── web/                # React supervisor console (Milestone 4)
└── docs/
    └── api.md
```

## Milestone status

| # | Milestone | Status |
|---|-----------|--------|
| 1 | Backend foundation | ✅ done (29 tests, 95% cov) |
| 2 | Scan ingest + validation (V-01..V-07) | ✅ done (49 tests, 93% cov) |
| 3 | Android MVP | ✅ authored to spec (not compiled here — see [android/README.md](android/README.md)) |
| 4 | Exports + supervisor console | ✅ done (exports + round-trip + WS + React console) |
| 5 | End-of-string/plant rules + sign-off | ✅ done (rules + sign-off gate) |
| 6 | Hardening + docs | ✅ acceptance checklist, scale seed, API docs |

Backend: **68 tests, 93% coverage**. See **[docs/acceptance.md](docs/acceptance.md)** for the §13 acceptance-criteria status and **[docs/decisions.md](docs/decisions.md)** for the locked design decisions.

## Key design decisions

Four PRD ambiguities were resolved before the build (see `docs/decisions.md`):

1. **Migrations** — the full domain schema is created up front; M1 only wires CRUD for the config entities.
2. **`expected_total_panels`** — stored as the simple product on the spec; the plant-level count check (P-01) is authoritative against the sum of per-string `expected_panel_count` once a layout exists.
3. **Round-trip losslessness** — guaranteed for the block format on core fields (`inverter, string, tracker, position, serial`); flat non-core columns are best-effort.
4. **Anomaly severities** — count/coverage anomalies (E-01..E-03, P-01..P-03) are `error` and gate sign-off; manifest reconciliation (P-04/P-05) are `warning`.

Engineering notes: the `String` domain entity is implemented as class `PvString` / table `strings` (reserved-word collision); SQLAlchemy runs in async mode (asyncpg).

# Design decisions

PRD ambiguities resolved before the build (approved 2026-06-13).

## 1. Migration scope (Milestone 1)
**Decision:** Create the **full** domain schema (all entities in §4.1, including `ModuleScan`,
`Anomaly`, `ShipmentManifest`, `ScanException`, `SignOff`, `User`) in the initial Alembic
migration up front. Milestone 1 only wires **CRUD** for the config entities
(`Plant`, `PlantSpecification`, `Inverter`, `PvString`, `Position`).
**Why:** one coherent migration avoids FK-ordering churn and repeated migrations as later
milestones add endpoints over tables that already exist.

## 2. `expected_total_panels` for non-uniform plants
**Decision:** Store the simple product (`panels_per_string × strings_per_inverter × inverters`)
on the specification as the headline figure. The plant-level count check **P-01** (Milestone 5)
is authoritative against the **sum of per-string `expected_panel_count`** once a layout is imported.
**Why:** real plants have partial/heterogeneous strings; the product is a useful headline but the
per-string sum is the correct basis for completeness checks.

## 3. Round-trip losslessness (§14.5 / §13)
**Decision:** Guarantee a byte-identical `export → import → re-export` for the **block** format on
the core fields (`inverter, string, tracker, position, serial`), matching §14.5's "with respect to
core fields". The flat export round-trips core fields; non-core columns (manufacturer, model,
status, timestamps, GPS, photos) are best-effort.
**Why:** the flat format carries fields the importer cannot always reconstruct exactly; scoping the
hard guarantee to the block format keeps the round-trip harness deterministic.

## 4. Anomaly severities for end-of-string / end-of-plant rules
**Decision:** Count/coverage anomalies (`E-01`, `E-02`, `E-03`, `P-01`, `P-02`, `P-03`) are
`error` severity and **gate sign-off**; manifest reconciliation (`P-04` `manifest_orphan`,
`P-05` `manifest_missing`) are `warning` and do not block sign-off.
**Why:** §7 omits severities for these rules, yet severity is what gates sign-off (§7.4). This
balances rigor against letting manifest paperwork stall a sign-off.

## Engineering notes
- **`String` → `PvString` / table `strings`.** Avoids the reserved-word collision with the
  built-in `String` type in Python/SQLAlchemy/Kotlin/SQL. The domain term and the API path
  (`/api/plants/{id}/strings`) keep the name "string".
- **Async SQLAlchemy 2.x (asyncpg).** Matches FastAPI, the native WebSocket supervisor feed
  (§9.6), and the throughput NFRs (§11).
- **PostGIS** (`postgis/postgis:16-3.4`) for `Plant.location_geo`; scan GPS is stored as plain
  lat/lon/accuracy floats per §4.1.
- **Enums** are stored as their lowercase string values in `VARCHAR` + `CHECK` columns
  (`native_enum=False`) to keep Alembic migrations simple.
- **Sync `30 s` cadence (Android, M3):** WorkManager's periodic floor is 15 min, so the 30 s tick
  is driven by the foreground scanner service; WorkManager handles the durable retry/backoff path.

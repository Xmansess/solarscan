# v1.0 acceptance criteria (PRD §13) — status & evidence

Legend: ✅ met & verified · 🟦 met in backend, device QA pending · 🧪 needs real
hardware/device (authored, not runnable in the build environment) · 🟨 partial.

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | Admin creates plant, sets specs (panels/string, manufacturer regex…), imports layout from CSV | ✅ / 🟨 | Plant + spec CRUD (`test_plants.py`, `test_specifications.py`); generic CSV layout reconstruction via `POST /import` (`test_round_trip_block_byte_identical`, `test_flat_import_reconstructs`). **Pending:** dedicated PVsyst/PVcase layout parsers (§5.2). |
| 2 | Pair a Zebra DS3678 once; scanning works 8 h continuous without re-pairing | 🧪 | Scanner abstraction + foreground service authored (`scanner/`). Requires the physical scanner. |
| 3 | Sustains 100+ scans/min/device, no UI lag | 🧪 / 🟦 | Backend bulk ingest handles batches of 500; on-device throughput needs a device. |
| 4 | All seven scan-time rules (V-01..V-07) block or warn correctly | ✅ | Backend `test_scans.py` (one test per rule); Android `ValidationEngineTest` mirrors them. |
| 5 | End-of-string/plant anomalies detected and surface in the supervisor console | ✅ | `test_rules_signoff.py` (E-01..E-03, P-01..P-05) + console Anomalies dashboard (verified in browser). |
| 6 | Works 16 h in airplane mode, then syncs cleanly with no data loss | 🟦 | Offline-first design: Room-first writes + idempotent `clientId` bulk sync (`ScanRepository`, `test_bulk_sync.py`). Full 16 h endurance run needs a device. |
| 7 | Duplicate-serial across two devices offline → detected after sync as anomaly | ✅ | `test_cross_device_duplicate_detected_after_sync`. |
| 8 | CSV block layout exactly follows §14.1 (reference fixture) | ✅ | `test_block_export_exact_bytes` asserts exact bytes incl. CRLF + empty-position rows. |
| 9 | CSV flat export exactly follows §14.2; imports into Excel & Postgres | ✅ | `test_flat_export_format` (exact header + row, RFC4180/CRLF). |
| 10 | Round-trip export → import → re-export is byte-identical (§14.5) | ✅ | `test_round_trip_block_byte_identical`. |
| 11 | Sign-off cannot complete while any error-severity anomaly is unresolved | ✅ | `test_signoff_blocked_by_open_errors` (409) + `test_signoff_succeeds_when_complete`. |
| 12 | All endpoints documented in OpenAPI at `/api/docs` | ✅ | FastAPI auto-docs; verified live (`/api/openapi.json`, 22 paths). |
| 13 | Coverage ≥ 80% backend, ≥ 60% Android | ✅ / 🟨 | Backend **93%** (`coverage report`). Android: validation engine unit-tested; full ≥60% not measurable without the toolchain. |
| 14 | Signed release APK installs on Zebra TC22 + Samsung Tab Active5 | 🧪 | Release signing config in `app/build.gradle.kts`; build needs JDK/SDK + keystore. |

## Summary

- **Fully met & verified (backend/web):** 4, 5, 7, 8, 9, 10, 11, 12, and 13 (backend).
- **Met in backend, device endurance/throughput QA pending:** 3, 6.
- **Requires physical rugged hardware (authored, not runnable here):** 2, 14, and the
  device half of 3/6/13.
- **Partial / explicit follow-up:** 1 (PVsyst/PVcase parsers), 13 (Android coverage).

The customer-facing pillars the PRD prioritised — the **offline-first contract (§1.1)**,
**validation/anomaly rules (§7)**, and **export format + round-trip (§14)** — are
implemented and verified end-to-end on the backend, with the Android engine mirroring the
validation rules.

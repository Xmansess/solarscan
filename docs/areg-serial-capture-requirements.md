# Serial Capture & ID⇄SN Pairing — Requirements

**Product:** Serial-number capture for the Areg.AI field app + platform
**Status:** Draft v1 · June 2026 · Owner: Areg.AI
**Purpose:** Add module serial-number (SN) scanning to the existing Areg.AI field app and
pair each scanned SN with the panel **ID** that already exists in the Areg.AI digital twin,
then import the pairings to the platform.

---

## 1. Core model

Areg.AI already has:
- A **digital twin** — each panel is a record with an **ID**, a position
  (`inverter / string / position`), expected manufacturer/model, and GPS.
- A **field app** connected to the **web platform**.

The new capability:

> Scan each module's **serial (SN)** in the field → **pair SN ⇄ the twin's existing panel ID**
> → import to the platform so every twin panel record carries its SN.

Principles:
- The **twin is the source of truth** for positions/IDs. The app **binds SNs to IDs that
  already exist** — it does not create layout.
- Target end-state: every panel ID has exactly **one** SN, and every SN maps to exactly
  **one** panel ID (1:1).

---

## 2. How it works (end-to-end)

1. **Pull section layout offline** — the app downloads panel IDs + positions (+GPS, expected
   manufacturer/model) for the assigned section/inverter.
2. **Scan & pair** — three modes:
   - **Walk (sequential):** the app shows the *next expected panel* (ID + position); the tech
     scans; the SN auto-pairs to that ID; the pointer advances. Fastest for full sections.
   - **Pick (explicit):** the tech taps a panel on the map/list, then scans → pairs to that
     exact ID. For spot/repair work.
   - **Assist:** GPS suggests the nearest *unpaired* panel; camera-OCR reads the SN off the
     label when no Bluetooth scanner is present.
3. **Validate in real time** (offline, against cached config).
4. **Store offline-first** — every pairing is written to the device first.
5. **Sync & import** — SNs are pushed to the platform; the platform writes each SN onto its
   twin panel record (idempotent; conflicts flagged).
6. **QA & close** — gaps / duplicates / orphans surfaced; resolve; sign-off; export closeout.

---

## 3. Functional requirements

### A. Layout / twin sync
- **R-TWIN-1** Download the assigned section's panel IDs, positions, expected
  manufacturer/model and GPS, cached on device for offline use.
- **R-TWIN-2** Show per-panel pairing state (unpaired / paired / flagged) in a list and on a map.
- **R-TWIN-3** Re-sync layout deltas without losing local unsynced pairings.

### B. Scan input
- **R-SCAN-1** Accept Bluetooth/industrial scanners (Zebra DataWedge, Honeywell), HID
  keyboard-wedge, **camera OCR**, and manual entry — one unified input stream.
- **R-SCAN-2** After each scan, clear + keep focus, ready for the next module (continuous scanning).
- **R-SCAN-3** Beep / haptic / colour feedback per outcome (accept / warning / blocked).

### C. Pairing (the core)
- **R-PAIR-1** Each scan resolves to **exactly one panel ID**; store `(panel_id, SN)` with
  timestamp, user, device, GPS, entry method.
- **R-PAIR-2** **1:1 integrity** — flag/block a SN already paired to another panel (duplicate)
  and a panel that already holds a different SN (occupied/conflict).
- **R-PAIR-3** **Re-pair / swap** (replace a panel's SN) with a reason code, preserving the
  previous SN in history.
- **R-PAIR-4** Track unpaired panels (gaps) and orphan SNs (scanned, no matching panel) for
  end-of-section reconciliation.

### D. Validation (real-time, offline)
- **R-VAL-1** SN matches the configured **format regex** per manufacturer.
- **R-VAL-2** SN appears on the **OEM master serial list / shipment manifest** (warn if not).
- **R-VAL-3** Manufacturer/model match the twin's **expected** for that position.
- **R-VAL-4** **Batch/pallet consistency** (panels in a string share expected prefix/pallet).
- **R-VAL-5** Sequence check in walk mode (out-of-order → warning).

### E. Offline-first (non-negotiable)
- **R-OFF-1** Full shift (16h+) with no server/internet — login (cached credential/biometric),
  layout, validation, pairing and export all work offline.
- **R-OFF-2** Pairings written to local DB first; the network is never on the scan critical path.
- **R-OFF-3** Visible sync state: pending count, last sync, online/offline.

### F. Sync & platform import / pairing
- **R-IMP-1** Batched, **idempotent** upload (device-generated key) — re-sync never double-pairs.
- **R-IMP-2** On import, the platform writes the SN to the twin panel record; **conflict
  resolution** if the panel already holds a different SN (flag for supervisor; keep both in audit).
- **R-IMP-3** **Cross-device duplicate detection** — same SN from two devices offline → flagged
  after sync.
- **R-IMP-4** Bidirectional: a panel paired on another device shows as paired when this device
  re-syncs.

### G. Exceptions & edits
- **R-EXC-1** Skip a panel with a required reason (damaged / missing / obstructed).
- **R-EXC-2** Edit / clear any panel's SN from the section table.
- **R-EXC-3** Attach a **photo** to a panel / pairing (damage evidence).

### H. Supervisor / QA
- **R-QA-1** Live progress per inverter/string/section (paired / expected, %), bottleneck view.
- **R-QA-2** Anomaly dashboard (gaps, duplicates, conflicts, orphans) with resolve / accept.
- **R-QA-3** **Sign-off gated** on no unresolved error-severity anomalies.

### I. Export / handoff / warranty
- **R-EXP-1** On-device + platform export of the ID⇄SN map (block CSV/XLSX + flat), shareable offline.
- **R-EXP-2** **Closeout / "digital birth certificate"** bundle: as-built + ID⇄SN + tests +
  sign-off + photos.
- **R-EXP-3** **Warranty-claim export** keyed by SN + panel + fault.

---

## 4. Competitor-informed requirements

| Competitor | What they do | Requirement it drives |
|---|---|---|
| **RaptorMaps** | Scan → twin, validate vs OEM master list, auto-pair SN↔module, geo-tag to as-built, phone camera + BT scanner, ~1M serials in <20 days | R-VAL-2, R-PAIR-1, R-SCAN-1, NFR scale |
| **Zeitview** | Mobile/drone scan → permanent SN record in the twin | R-IMP-1/2, multi-modal capture |
| **Sitemark** | Serial registration + mapping, "2 ways to complete the twin", punch list, digital closeout package | R-PAIR walk/pick modes, R-QA-2, R-EXP-2 |
| **Above Surveying** | Aerial EL/thermal fault → root cause + task list | R-EXP-3 + future: link SN to fault history (diagnosis-ready) |

---

## 5. Non-functional requirements
- **Scale/throughput:** 100+ scans/min/device, ~15k/day/tech; platform import of 100k+
  pairings; reference benchmark like RaptorMaps' ~1M/20 days.
- **Hardware:** rugged Android (Zebra/Honeywell/Samsung) + Bluetooth/integrated scanners;
  camera fallback.
- **Security:** encrypted at-rest on device; per-role access; auditable pairing history.
- **Accuracy:** scan-to-pair < 120 ms; camera-OCR ≥ 95% read-rate target.

## 6. Acceptance criteria (key)
- Every panel ID in a completed section ends with exactly one SN; zero orphans/duplicates at sign-off.
- A full section scanned offline (server down) then synced → all pairings imported, conflicts
  flagged, no data loss.
- Re-import is idempotent (byte-stable ID⇄SN map).
- Closeout export reproduces the ID⇄SN map exactly.

---

## 7. Reuse from the SolarScan prototype

The SolarScan build already implements the hard parts, directly portable:
- **Validation engine V-01..V-07** (unit-tested) → R-VAL-*.
- **Offline-first local queue + idempotent batch sync** → R-OFF-*, R-IMP-1/3.
- **On-device CSV export + share sheet** → R-EXP-1.
- **String table + per-position edit/clear, walk-pointer auto-advance** → R-TWIN-2, R-PAIR-3, R-EXC-2.

The main **net-new** work for Areg.AI is binding to the **twin's existing panel IDs**
(R-TWIN-1/3, R-PAIR-1/2, R-IMP-2/4) rather than creating layout.

## 8. Suggested phasing

| Phase | Scope |
|---|---|
| **MVP** | R-TWIN-1, R-SCAN-1 (BT + manual), walk-mode pairing R-PAIR-1/2, R-VAL-1/3, R-OFF-1/2, R-IMP-1/2, R-EXP-1 |
| **v1.1** | Camera OCR, pick mode + map, R-VAL-2 (OEM list), exceptions + photos, R-QA-*, sign-off |
| **v1.2** | Closeout bundle (R-EXP-2), warranty export (R-EXP-3), cross-device conflicts (R-IMP-3/4), scale hardening |
| **Later** | Diagnosis-ready: link SN ⇄ fault history from thermal/EL inspections |

---

*Sources: RaptorMaps (scan-into-digital-twin; SN scanning specs; 1M-modules case study),
Zeitview (serial scanning for warranty), Sitemark ("2 ways to complete your digital twin";
construction-management research).*

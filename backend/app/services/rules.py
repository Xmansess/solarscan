"""End-of-string (E-01..E-03) and end-of-plant (P-01..P-05) rules (PRD §7.2, §7.3).

Severities (locked decision): count/coverage rules (E-01..E-03, P-01..P-03) are
``error`` and gate sign-off; manifest reconciliation (P-04, P-05) are ``warning``.
``recompute_anomalies`` is idempotent: it clears open, unresolved computed-type
anomalies and regenerates them.
"""
from __future__ import annotations

from collections import Counter

from sqlalchemy import and_, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Anomaly, Inverter, ModuleScan, Plant, Position, PvString, ShipmentManifest
from app.models.enums import AnomalyStatus, AnomalyType, Severity

# Anomaly types produced by the end-of-string / end-of-plant rules (vs scan-time rules).
COMPUTED_TYPES = {
    AnomalyType.string_count_mismatch,
    AnomalyType.missing_position,
    AnomalyType.empty_string,
    AnomalyType.inverter_undercount,
    AnomalyType.unscanned_tracker,
    AnomalyType.manifest_orphan,
    AnomalyType.manifest_missing,
}


async def _placed_indices_by_string(db: AsyncSession, plant_id) -> dict:
    rows = (
        await db.execute(
            select(Position.string_id, Position.position_index)
            .join(ModuleScan, and_(
                ModuleScan.position_id == Position.id,
                ModuleScan.deleted_at.is_(None),
            ))
            .join(PvString, Position.string_id == PvString.id)
            .join(Inverter, PvString.inverter_id == Inverter.id)
            .where(Inverter.plant_id == plant_id)
        )
    ).all()
    result: dict = {}
    for string_id, idx in rows:
        result.setdefault(string_id, set()).add(idx)
    return result


async def recompute_anomalies(db: AsyncSession, plant: Plant) -> dict:
    # Idempotent: drop open, unresolved computed anomalies before regenerating.
    await db.execute(
        delete(Anomaly).where(
            Anomaly.plant_id == plant.id,
            Anomaly.status == AnomalyStatus.open,
            Anomaly.type.in_(COMPUTED_TYPES),
        )
    )

    string_rows = (
        await db.execute(
            select(PvString, Inverter.code)
            .join(Inverter, PvString.inverter_id == Inverter.id)
            .where(Inverter.plant_id == plant.id)
        )
    ).all()
    placed = await _placed_indices_by_string(db, plant.id)

    created: Counter = Counter()

    def add(atype: AnomalyType, severity: Severity, detail: dict) -> None:
        db.add(
            Anomaly(plant_id=plant.id, type=atype, severity=severity,
                    status=AnomalyStatus.open, detail=detail)
        )
        created[atype.value] += 1

    # Per-inverter bookkeeping for P-03.
    complete_by_inverter: Counter = Counter()
    tracker_scan_counts: Counter = Counter()
    total_scanned = 0
    total_expected = 0

    for pv, inv_code in string_rows:
        indices = placed.get(pv.id, set())
        count = len(indices)
        total_scanned += count
        total_expected += pv.expected_panel_count
        if pv.tracker_code:
            tracker_scan_counts[pv.tracker_code] += count

        if count == 0:
            # E-03 — string has no scans at all.
            add(AnomalyType.empty_string, Severity.error,
                {"rule": "E-03", "inverter": inv_code, "string": pv.code})
        else:
            # E-01 — string has exactly expected_panels_per_string scanned.
            if count != pv.expected_panel_count:
                add(AnomalyType.string_count_mismatch, Severity.error,
                    {"rule": "E-01", "level": "string", "inverter": inv_code,
                     "string": pv.code, "expected": pv.expected_panel_count, "actual": count})
            # E-02 — positions 1..N all filled (no gaps).
            for idx in range(1, pv.expected_panel_count + 1):
                if idx not in indices:
                    add(AnomalyType.missing_position, Severity.error,
                        {"rule": "E-02", "inverter": inv_code, "string": pv.code, "position": idx})

        if count == pv.expected_panel_count and count > 0:
            complete_by_inverter[inv_code] += 1

    # Inverter expected_string_count for P-03.
    inv_rows = (
        await db.execute(
            select(Inverter.code, Inverter.expected_string_count).where(
                Inverter.plant_id == plant.id
            )
        )
    ).all()

    # P-01 — total scans == sum of per-string expected counts (decision #2).
    if total_scanned != total_expected:
        add(AnomalyType.string_count_mismatch, Severity.error,
            {"rule": "P-01", "level": "plant", "expected": total_expected, "actual": total_scanned})

    # P-02 — every tracker has at least one scan.
    for tracker, scanned in tracker_scan_counts.items():
        if scanned == 0:
            add(AnomalyType.unscanned_tracker, Severity.error,
                {"rule": "P-02", "tracker": tracker})

    # P-03 — every inverter has expected_strings_per_inverter complete strings.
    for inv_code, expected_strings in inv_rows:
        complete = complete_by_inverter.get(inv_code, 0)
        if expected_strings and complete < expected_strings:
            add(AnomalyType.inverter_undercount, Severity.error,
                {"rule": "P-03", "inverter": inv_code,
                 "expected_complete_strings": expected_strings, "complete_strings": complete})

    # P-04 / P-05 — manifest reconciliation (warnings).
    manifest_lists = (
        await db.scalars(
            select(ShipmentManifest.serials).where(ShipmentManifest.plant_id == plant.id)
        )
    ).all()
    manifest_serials: set = set()
    for serials in manifest_lists:
        manifest_serials.update(serials or [])

    scan_serials = set(
        (
            await db.scalars(
                select(ModuleScan.serial).where(
                    ModuleScan.plant_id == plant.id, ModuleScan.deleted_at.is_(None)
                )
            )
        ).all()
    )

    if manifest_serials:
        # P-04 — every manifest serial is installed/held/returned.
        for serial in manifest_serials - scan_serials:
            add(AnomalyType.manifest_orphan, Severity.warning,
                {"rule": "P-04", "serial": serial})
        # P-05 — every installed serial appears on some manifest.
        for serial in scan_serials - manifest_serials:
            add(AnomalyType.manifest_missing, Severity.warning,
                {"rule": "P-05", "serial": serial})

    return {"created": sum(created.values()), "by_type": dict(created)}


async def plant_stats(db: AsyncSession, plant_id) -> dict:
    scanned = await db.scalar(
        select(func.count(ModuleScan.id)).where(
            ModuleScan.plant_id == plant_id, ModuleScan.deleted_at.is_(None)
        )
    ) or 0
    expected = await db.scalar(
        select(func.coalesce(func.sum(PvString.expected_panel_count), 0))
        .join(Inverter, PvString.inverter_id == Inverter.id)
        .where(Inverter.plant_id == plant_id)
    ) or 0
    open_anomalies = await db.scalar(
        select(func.count(Anomaly.id)).where(
            Anomaly.plant_id == plant_id, Anomaly.status == AnomalyStatus.open
        )
    ) or 0
    open_errors = await db.scalar(
        select(func.count(Anomaly.id)).where(
            Anomaly.plant_id == plant_id,
            Anomaly.status == AnomalyStatus.open,
            Anomaly.severity == Severity.error,
        )
    ) or 0
    return {
        "plant_id": str(plant_id),
        "scanned": int(scanned),
        "expected": int(expected),
        "open_anomalies": int(open_anomalies),
        "open_errors": int(open_errors),
    }

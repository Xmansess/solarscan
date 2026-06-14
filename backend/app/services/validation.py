"""Server-authoritative scan validation rules V-01..V-07 (PRD §7.1).

The mobile app runs the equivalent rules locally against cached config for instant
feedback; the backend re-runs them on receipt. Because synced scans are facts that
already happened on a device, the backend does not *reject* — it records the scan and
attaches anomalies for any violation. ``blocked`` reports whether the mobile client
would have blocked at capture (any error-severity anomaly).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ModuleScan, Position, ShipmentManifest
from app.models.enums import AnomalyType, Severity


@dataclass
class DetectedAnomaly:
    type: AnomalyType
    severity: Severity
    detail: dict


@dataclass
class ValidationOutcome:
    manufacturer: str | None = None
    model: str | None = None
    anomalies: list[DetectedAnomaly] = field(default_factory=list)  # persisted
    warnings: list[DetectedAnomaly] = field(default_factory=list)  # transient (V-06)

    @property
    def blocked(self) -> bool:
        return any(a.severity == Severity.error for a in self.anomalies)


def match_manufacturer_rule(spec, serial: str) -> dict | None:
    """Return the first manufacturer rule whose ``allowed_sn_regex`` matches (V-01)."""
    if spec is None:
        return None
    for rule in spec.panel_manufacturers or []:
        pattern = rule.get("allowed_sn_regex")
        if not pattern:
            continue
        try:
            if re.match(pattern, serial):
                return rule
        except re.error:
            continue
    return None


async def _count_active_scans_in_string(
    db: AsyncSession, string_id, exclude_scan_id=None
) -> int:
    stmt = (
        select(func.count(ModuleScan.id))
        .join(Position, ModuleScan.position_id == Position.id)
        .where(Position.string_id == string_id, ModuleScan.deleted_at.is_(None))
    )
    if exclude_scan_id is not None:
        stmt = stmt.where(ModuleScan.id != exclude_scan_id)
    return (await db.scalar(stmt)) or 0


async def _active_serials_in_string(
    db: AsyncSession, string_id, exclude_scan_id=None
) -> list[str]:
    stmt = (
        select(ModuleScan.serial)
        .join(Position, ModuleScan.position_id == Position.id)
        .where(Position.string_id == string_id, ModuleScan.deleted_at.is_(None))
    )
    if exclude_scan_id is not None:
        stmt = stmt.where(ModuleScan.id != exclude_scan_id)
    return list((await db.scalars(stmt)).all())


async def validate_scan(
    db: AsyncSession,
    *,
    plant_id,
    spec,
    position: Position | None,
    serial: str,
    manufacturer: str | None,
    model: str | None,
    exclude_scan_id=None,
) -> ValidationOutcome:
    outcome = ValidationOutcome(manufacturer=manufacturer, model=model)

    # V-01 — serial matches a configured manufacturer regex.
    matched = match_manufacturer_rule(spec, serial)
    if spec is not None and (spec.panel_manufacturers or []):
        if matched is None:
            outcome.anomalies.append(
                DetectedAnomaly(
                    AnomalyType.invalid_format,
                    Severity.error,
                    {"rule": "V-01", "serial": serial,
                     "message": "serial matches no configured manufacturer regex"},
                )
            )
        else:
            outcome.manufacturer = outcome.manufacturer or matched.get("manufacturer")
            outcome.model = outcome.model or matched.get("model")

    # V-02 — serial not already used elsewhere in the plant.
    dup_stmt = select(ModuleScan).where(
        ModuleScan.plant_id == plant_id,
        ModuleScan.serial == serial,
        ModuleScan.deleted_at.is_(None),
    )
    if exclude_scan_id is not None:
        dup_stmt = dup_stmt.where(ModuleScan.id != exclude_scan_id)
    other = await db.scalar(dup_stmt.limit(1))
    if other is not None:
        outcome.anomalies.append(
            DetectedAnomaly(
                AnomalyType.duplicate_serial,
                Severity.error,
                {"rule": "V-02", "serial": serial,
                 "existing_scan_id": str(other.id),
                 "existing_position_id": str(other.position_id) if other.position_id else None},
            )
        )

    # V-03 — manufacturer/model match the position's expectation (if specified).
    if position is not None:
        if (position.expected_manufacturer and outcome.manufacturer
                and position.expected_manufacturer != outcome.manufacturer):
            outcome.anomalies.append(
                DetectedAnomaly(
                    AnomalyType.wrong_manufacturer, Severity.error,
                    {"rule": "V-03", "expected": position.expected_manufacturer,
                     "got": outcome.manufacturer},
                )
            )
        if (position.expected_model and outcome.model
                and position.expected_model != outcome.model):
            outcome.anomalies.append(
                DetectedAnomaly(
                    AnomalyType.wrong_model, Severity.error,
                    {"rule": "V-03", "expected": position.expected_model,
                     "got": outcome.model},
                )
            )

    # V-04 — position is empty (not already occupied).
    if position is not None:
        occ_stmt = select(ModuleScan).where(
            ModuleScan.position_id == position.id, ModuleScan.deleted_at.is_(None)
        )
        if exclude_scan_id is not None:
            occ_stmt = occ_stmt.where(ModuleScan.id != exclude_scan_id)
        occupant = await db.scalar(occ_stmt.limit(1))
        if occupant is not None:
            outcome.anomalies.append(
                DetectedAnomaly(
                    AnomalyType.position_occupied, Severity.error,
                    {"rule": "V-04", "existing_scan_id": str(occupant.id)},
                )
            )

    # V-05 — scan is at the expected next position (row-walk heuristic).
    if position is not None:
        count_in_string = await _count_active_scans_in_string(
            db, position.string_id, exclude_scan_id
        )
        expected_next = count_in_string + 1
        if position.position_index != expected_next:
            outcome.anomalies.append(
                DetectedAnomaly(
                    AnomalyType.out_of_sequence, Severity.warning,
                    {"rule": "V-05", "expected_position": expected_next,
                     "got_position": position.position_index},
                )
            )

    # V-06 — serial appears on at least one shipment manifest (transient warning).
    manifest_count = await db.scalar(
        select(func.count(ShipmentManifest.id)).where(
            ShipmentManifest.plant_id == plant_id
        )
    )
    if manifest_count:
        on_manifest = await db.scalar(
            select(func.count(ShipmentManifest.id)).where(
                ShipmentManifest.plant_id == plant_id,
                ShipmentManifest.serials.contains([serial]),
            )
        )
        if not on_manifest:
            outcome.warnings.append(
                DetectedAnomaly(
                    AnomalyType.manifest_missing, Severity.warning,
                    {"rule": "V-06", "serial": serial,
                     "message": "serial not found on any shipment manifest"},
                )
            )

    # V-07 — batch prefix matches other panels already in this string.
    if matched and position is not None:
        rules = matched.get("batch_prefix_rules") or {}
        prefix_len = rules.get("shared_prefix_length")
        if prefix_len:
            prefix = serial[:prefix_len]
            others = await _active_serials_in_string(
                db, position.string_id, exclude_scan_id
            )
            conflicting = [s for s in others if s[:prefix_len] != prefix]
            if conflicting:
                outcome.anomalies.append(
                    DetectedAnomaly(
                        AnomalyType.batch_mismatch, Severity.warning,
                        {"rule": "V-07", "prefix": prefix,
                         "prefix_length": prefix_len,
                         "conflicting_count": len(conflicting)},
                    )
                )

    return outcome

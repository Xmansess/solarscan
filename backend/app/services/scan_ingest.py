"""Scan ingestion: idempotent persistence + validation + anomaly creation.

Used by both the single and bulk endpoints. Scans are persisted regardless of
validation outcome (they are facts that happened on a device); violations become
``Anomaly`` rows. Idempotency is keyed on the device-generated ``client_id``.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import Principal
from app.models import Anomaly, Inverter, ModuleScan, Plant, Position, PvString, User
from app.models.enums import AnomalyStatus, Severity
from app.schemas.scan import PositionRef, ScanInput
from app.services.specification import get_current_specification
from app.services.validation import DetectedAnomaly, validate_scan


@dataclass
class ScanResult:
    scan: ModuleScan
    anomalies: list[Anomaly] = field(default_factory=list)
    warnings: list[DetectedAnomaly] = field(default_factory=list)
    blocked: bool = False
    idempotent: bool = False
    status: str = "created"


async def ensure_user(db: AsyncSession, principal: Principal) -> uuid.UUID | None:
    """Get-or-create the User so scanned_by foreign keys always resolve (relevant
    for real OIDC users who have never hit dev-login)."""
    if principal.user_id is None:
        return None
    user = await db.get(User, principal.user_id)
    if user is None:
        db.add(
            User(
                id=principal.user_id,
                email=principal.email or f"{principal.sub}@oidc.local",
                display_name=principal.name,
                role=principal.role,
            )
        )
        await db.flush()
    return principal.user_id


async def resolve_position(
    db: AsyncSession, plant_id, ref: PositionRef | None
) -> Position | None:
    if ref is None:
        return None
    inverter = await db.scalar(
        select(Inverter).where(Inverter.plant_id == plant_id, Inverter.code == ref.inverter)
    )
    if inverter is None:
        return None
    pv = await db.scalar(
        select(PvString).where(
            PvString.inverter_id == inverter.id, PvString.code == ref.string
        )
    )
    if pv is None:
        return None
    return await db.scalar(
        select(Position).where(
            Position.string_id == pv.id, Position.position_index == ref.position
        )
    )


async def ingest_scan(
    db: AsyncSession, plant: Plant, principal: Principal, data: ScanInput
) -> ScanResult:
    # Idempotency: a re-synced scan with a known client_id returns the existing record.
    if data.client_id is not None:
        existing = await db.scalar(
            select(ModuleScan).where(ModuleScan.client_id == data.client_id)
        )
        if existing is not None:
            anomalies = list(
                (await db.scalars(select(Anomaly).where(Anomaly.scan_id == existing.id))).all()
            )
            return ScanResult(
                scan=existing,
                anomalies=anomalies,
                blocked=any(a.severity == Severity.error for a in anomalies),
                idempotent=True,
                status="duplicate",
            )

    position = await resolve_position(db, plant.id, data.position_ref)
    spec = await get_current_specification(db, plant.id)
    user_id = await ensure_user(db, principal)

    outcome = await validate_scan(
        db,
        plant_id=plant.id,
        spec=spec,
        position=position,
        serial=data.serial,
        manufacturer=data.manufacturer,
        model=data.model,
    )

    scan = ModuleScan(
        plant_id=plant.id,
        position_id=position.id if position is not None else None,
        serial=data.serial,
        manufacturer=outcome.manufacturer,
        model=outcome.model,
        status=data.status,
        scanned_at=data.scanned_at or datetime.now(timezone.utc),
        scanned_by=user_id,
        device_id=data.device_id,
        app_version=data.app_version,
        gps_lat=data.gps_lat,
        gps_lon=data.gps_lon,
        gps_accuracy_m=data.gps_accuracy_m,
        entry_method=data.entry_method,
        photo_refs=data.photo_refs or [],
        raw_payload=data.raw_payload,
        client_id=data.client_id,
    )
    db.add(scan)
    await db.flush()  # assign id; make visible to dup/occupied checks for later scans in a batch

    created: list[Anomaly] = []
    for det in outcome.anomalies:
        anomaly = Anomaly(
            plant_id=plant.id,
            scan_id=scan.id,
            type=det.type,
            severity=det.severity,
            status=AnomalyStatus.open,
            detail=det.detail,
        )
        db.add(anomaly)
        created.append(anomaly)
    if created:
        await db.flush()

    return ScanResult(
        scan=scan,
        anomalies=created,
        warnings=outcome.warnings,
        blocked=outcome.blocked,
        idempotent=False,
        status="created",
    )

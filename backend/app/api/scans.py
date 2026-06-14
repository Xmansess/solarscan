from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db, get_plant_or_404, require_roles
from app.core.security import Principal
from app.models import Inverter, ModuleScan, Position, PvString
from app.models.enums import ScanStatus, UserRole
from app.schemas.scan import (
    AnomalyBrief,
    BulkScanRequest,
    BulkScanResponse,
    ScanInput,
    ScanRead,
    ScanResultRead,
    ScanUpdate,
)
from app.services.rules import plant_stats
from app.services.scan_ingest import ScanResult, ingest_scan
from app.ws.events import publish

router = APIRouter(prefix="/plants/{plant_id}/scans", tags=["scans"])

SCANNER_ROLES = (UserRole.admin, UserRole.site_lead, UserRole.technician)


def _to_result_read(result: ScanResult) -> ScanResultRead:
    return ScanResultRead(
        client_id=result.scan.client_id,
        scan_id=result.scan.id,
        accepted=True,
        idempotent=result.idempotent,
        blocked=result.blocked,
        status=result.status,
        anomalies=[
            AnomalyBrief(id=a.id, type=a.type, severity=a.severity, detail=a.detail)
            for a in result.anomalies
        ],
        warnings=[
            AnomalyBrief(type=w.type, severity=w.severity, detail=w.detail)
            for w in result.warnings
        ],
    )


@router.post("", response_model=ScanResultRead, status_code=status.HTTP_201_CREATED)
async def create_scan(
    plant_id: uuid.UUID,
    body: ScanInput,
    db: AsyncSession = Depends(get_db),
    user: Principal = Depends(require_roles(*SCANNER_ROLES)),
) -> ScanResultRead:
    plant = await get_plant_or_404(db, plant_id)
    result = await ingest_scan(db, plant, user, body)
    await db.commit()
    await publish(plant_id, "scan", {
        "scan_id": str(result.scan.id), "serial": result.scan.serial,
        "blocked": result.blocked, "status": result.status,
    })
    for anomaly in result.anomalies:
        await publish(plant_id, "anomaly", {
            "id": str(anomaly.id), "type": anomaly.type.value,
            "severity": anomaly.severity.value, "scan_id": str(result.scan.id),
        })
    await publish(plant_id, "progress", await plant_stats(db, plant_id))
    return _to_result_read(result)


@router.post("/bulk", response_model=BulkScanResponse)
async def bulk_scans(
    plant_id: uuid.UUID,
    body: BulkScanRequest,
    db: AsyncSession = Depends(get_db),
    user: Principal = Depends(require_roles(*SCANNER_ROLES)),
) -> BulkScanResponse:
    plant = await get_plant_or_404(db, plant_id)
    results = [await ingest_scan(db, plant, user, s) for s in body.scans]
    await db.commit()
    await publish(plant_id, "progress", await plant_stats(db, plant_id))
    reads = [_to_result_read(r) for r in results]
    return BulkScanResponse(
        results=reads,
        accepted=sum(1 for r in results if not r.idempotent),
        anomalies_created=sum(len(r.anomalies) for r in results if not r.idempotent),
    )


@router.get("", response_model=list[ScanRead])
async def list_scans(
    plant_id: uuid.UUID,
    scan_status: ScanStatus | None = Query(None, alias="status"),
    serial: str | None = None,
    inverter: str | None = None,
    string: str | None = None,
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(get_current_user),
) -> list[ModuleScan]:
    await get_plant_or_404(db, plant_id)
    stmt = select(ModuleScan).where(
        ModuleScan.plant_id == plant_id, ModuleScan.deleted_at.is_(None)
    )
    if scan_status is not None:
        stmt = stmt.where(ModuleScan.status == scan_status)
    if serial is not None:
        stmt = stmt.where(ModuleScan.serial == serial)
    if inverter is not None or string is not None:
        stmt = stmt.join(Position, ModuleScan.position_id == Position.id).join(
            PvString, Position.string_id == PvString.id
        ).join(Inverter, PvString.inverter_id == Inverter.id)
        if inverter is not None:
            stmt = stmt.where(Inverter.code == inverter)
        if string is not None:
            stmt = stmt.where(PvString.code == string)
    stmt = stmt.order_by(ModuleScan.scanned_at.desc()).limit(limit).offset(offset)
    return list((await db.scalars(stmt)).all())


async def _get_scan(db: AsyncSession, plant_id: uuid.UUID, scan_id: uuid.UUID) -> ModuleScan:
    scan = await db.get(ModuleScan, scan_id)
    if scan is None or scan.plant_id != plant_id or scan.deleted_at is not None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Scan not found")
    return scan


@router.get("/{scan_id}", response_model=ScanRead)
async def get_scan(
    plant_id: uuid.UUID,
    scan_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(get_current_user),
) -> ModuleScan:
    return await _get_scan(db, plant_id, scan_id)


@router.patch("/{scan_id}", response_model=ScanRead)
async def update_scan(
    plant_id: uuid.UUID,
    scan_id: uuid.UUID,
    body: ScanUpdate,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(require_roles(*SCANNER_ROLES)),
) -> ModuleScan:
    scan = await _get_scan(db, plant_id, scan_id)
    data = body.model_dump(exclude_unset=True)
    for field_name in ("status", "manufacturer", "model", "previous_scan_id"):
        if field_name in data:
            setattr(scan, field_name, data[field_name])
    await db.commit()
    await db.refresh(scan)
    return scan


@router.delete("/{scan_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_scan(
    plant_id: uuid.UUID,
    scan_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(require_roles(UserRole.admin, UserRole.site_lead)),
) -> Response:
    scan = await _get_scan(db, plant_id, scan_id)
    scan.deleted_at = datetime.now(timezone.utc)  # soft delete with audit trail
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)

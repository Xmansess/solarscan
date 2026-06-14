from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db, get_plant_or_404, require_roles
from app.core.security import Principal
from app.models import Anomaly
from app.models.enums import AnomalyStatus, AnomalyType, Severity, UserRole
from app.schemas.anomaly import AnomalyRead, AnomalyResolve
from app.schemas.signoff import RecomputeResult
from app.services.rules import recompute_anomalies
from app.ws.events import publish

router = APIRouter(prefix="/plants/{plant_id}/anomalies", tags=["anomalies"])


@router.get("", response_model=list[AnomalyRead])
async def list_anomalies(
    plant_id: uuid.UUID,
    anomaly_status: AnomalyStatus | None = Query(None, alias="status"),
    severity: Severity | None = None,
    type: AnomalyType | None = None,
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(get_current_user),
) -> list[Anomaly]:
    await get_plant_or_404(db, plant_id)
    stmt = select(Anomaly).where(Anomaly.plant_id == plant_id)
    if anomaly_status is not None:
        stmt = stmt.where(Anomaly.status == anomaly_status)
    if severity is not None:
        stmt = stmt.where(Anomaly.severity == severity)
    if type is not None:
        stmt = stmt.where(Anomaly.type == type)
    stmt = stmt.order_by(Anomaly.detected_at.desc()).limit(limit).offset(offset)
    return list((await db.scalars(stmt)).all())


@router.post("/recompute", response_model=RecomputeResult)
async def recompute(
    plant_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(require_roles(UserRole.admin, UserRole.site_lead)),
) -> RecomputeResult:
    plant = await get_plant_or_404(db, plant_id)
    result = await recompute_anomalies(db, plant)
    await db.commit()
    return RecomputeResult(**result)


@router.patch("/{anomaly_id}", response_model=AnomalyRead)
async def resolve_anomaly(
    plant_id: uuid.UUID,
    anomaly_id: uuid.UUID,
    body: AnomalyResolve,
    db: AsyncSession = Depends(get_db),
    user: Principal = Depends(require_roles(UserRole.admin, UserRole.site_lead)),
) -> Anomaly:
    anomaly = await db.get(Anomaly, anomaly_id)
    if anomaly is None or anomaly.plant_id != plant_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Anomaly not found")
    anomaly.status = body.status
    anomaly.resolution_note = body.resolution_note
    anomaly.resolved_at = datetime.now(timezone.utc)
    anomaly.resolved_by = user.user_id
    await db.commit()
    await db.refresh(anomaly)
    await publish(plant_id, "anomaly", {"id": str(anomaly.id), "status": anomaly.status.value})
    return anomaly

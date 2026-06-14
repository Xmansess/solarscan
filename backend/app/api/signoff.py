from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db, get_plant_or_404, require_roles
from app.core.security import Principal
from app.models import Anomaly, SignOff
from app.models.enums import AnomalyStatus, Severity, UserRole
from app.schemas.signoff import SignOffCreate, SignOffRead
from app.services.rules import plant_stats
from app.services.scan_ingest import ensure_user
from app.ws.events import publish

router = APIRouter(prefix="/plants/{plant_id}", tags=["signoff"])


@router.post("/signoff", response_model=SignOffRead, status_code=status.HTTP_201_CREATED)
async def create_signoff(
    plant_id: uuid.UUID,
    body: SignOffCreate,
    db: AsyncSession = Depends(get_db),
    user: Principal = Depends(require_roles(UserRole.admin, UserRole.site_lead)),
) -> SignOff:
    plant = await get_plant_or_404(db, plant_id)
    open_errors = await db.scalar(
        select(func.count(Anomaly.id)).where(
            Anomaly.plant_id == plant_id,
            Anomaly.status == AnomalyStatus.open,
            Anomaly.severity == Severity.error,
        )
    )
    if open_errors:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"{open_errors} unresolved error-severity anomalies must be resolved "
            "or accepted before sign-off",
        )
    user_id = await ensure_user(db, user)
    signed_at = datetime.now(timezone.utc)
    attestation = hashlib.sha256(
        f"{plant.id}|{body.scope.value}|{body.scope_ref}|{signed_at.isoformat()}".encode()
    ).hexdigest()
    signoff = SignOff(
        plant_id=plant_id,
        scope=body.scope,
        scope_ref_id=body.scope_ref,
        signed_by=user_id,
        signed_at=signed_at,
        attestation_hash=attestation,
    )
    db.add(signoff)
    await db.commit()
    await db.refresh(signoff)
    await publish(plant_id, "signoff", {"id": str(signoff.id), "scope": signoff.scope.value})
    return signoff


@router.get("/signoff", response_model=list[SignOffRead])
async def list_signoffs(
    plant_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(get_current_user),
) -> list[SignOff]:
    await get_plant_or_404(db, plant_id)
    rows = await db.scalars(
        select(SignOff).where(SignOff.plant_id == plant_id).order_by(SignOff.signed_at.desc())
    )
    return list(rows.all())


@router.get("/stats")
async def get_stats(
    plant_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(get_current_user),
) -> dict:
    await get_plant_or_404(db, plant_id)
    return await plant_stats(db, plant_id)

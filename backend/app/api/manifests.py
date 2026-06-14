from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db, get_plant_or_404, require_roles
from app.core.security import Principal
from app.models import ShipmentManifest
from app.models.enums import UserRole
from app.schemas.manifest import ManifestCreate, ManifestRead

router = APIRouter(prefix="/plants/{plant_id}/manifests", tags=["manifests"])


@router.get("", response_model=list[ManifestRead])
async def list_manifests(
    plant_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(get_current_user),
) -> list[ShipmentManifest]:
    await get_plant_or_404(db, plant_id)
    rows = await db.scalars(
        select(ShipmentManifest)
        .where(ShipmentManifest.plant_id == plant_id)
        .order_by(ShipmentManifest.created_at.desc())
    )
    return list(rows.all())


@router.post("", response_model=ManifestRead, status_code=status.HTTP_201_CREATED)
async def create_manifest(
    plant_id: uuid.UUID,
    body: ManifestCreate,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(require_roles(UserRole.admin, UserRole.site_lead)),
) -> ShipmentManifest:
    await get_plant_or_404(db, plant_id)
    manifest = ShipmentManifest(
        plant_id=plant_id,
        pallet_code=body.pallet_code,
        manufacturer=body.manufacturer,
        model=body.model,
        serials=body.serials or [],
        received_at=body.received_at,
    )
    db.add(manifest)
    await db.commit()
    await db.refresh(manifest)
    return manifest

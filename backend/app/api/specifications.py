from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db, get_plant_or_404, require_roles
from app.core.security import Principal
from app.models import PlantSpecification
from app.models.enums import UserRole
from app.schemas.specification import SpecificationCreate, SpecificationRead
from app.services.specification import create_specification, get_current_specification

router = APIRouter(prefix="/plants/{plant_id}", tags=["specifications"])


@router.post("/specification", response_model=SpecificationRead, status_code=status.HTTP_201_CREATED)
async def create_spec(
    plant_id: uuid.UUID,
    body: SpecificationCreate,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(require_roles(UserRole.admin)),
) -> SpecificationRead:
    await get_plant_or_404(db, plant_id)
    spec = await create_specification(db, plant_id, body)
    await db.commit()
    await db.refresh(spec)
    return spec


@router.get("/specification", response_model=SpecificationRead)
async def current_spec(
    plant_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(get_current_user),
) -> SpecificationRead:
    await get_plant_or_404(db, plant_id)
    spec = await get_current_specification(db, plant_id)
    if spec is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No specification set for this plant")
    return spec


@router.get("/specifications", response_model=list[SpecificationRead])
async def spec_history(
    plant_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(get_current_user),
) -> list[PlantSpecification]:
    await get_plant_or_404(db, plant_id)
    rows = (
        await db.scalars(
            select(PlantSpecification)
            .where(PlantSpecification.plant_id == plant_id)
            .order_by(PlantSpecification.version.desc())
        )
    ).all()
    return list(rows)

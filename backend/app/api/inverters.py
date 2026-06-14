from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    commit_or_conflict,
    get_current_user,
    get_db,
    get_inverter_in_plant,
    get_plant_or_404,
    require_roles,
)
from app.core.security import Principal
from app.models import Inverter
from app.models.enums import UserRole
from app.schemas.layout import InverterCreate, InverterRead, InverterUpdate

router = APIRouter(prefix="/plants/{plant_id}/inverters", tags=["inverters"])


@router.get("", response_model=list[InverterRead])
async def list_inverters(
    plant_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(get_current_user),
) -> list[Inverter]:
    await get_plant_or_404(db, plant_id)
    rows = (
        await db.scalars(
            select(Inverter).where(Inverter.plant_id == plant_id).order_by(Inverter.code)
        )
    ).all()
    return list(rows)


@router.post("", response_model=InverterRead, status_code=status.HTTP_201_CREATED)
async def create_inverter(
    plant_id: uuid.UUID,
    body: InverterCreate,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(require_roles(UserRole.admin)),
) -> Inverter:
    await get_plant_or_404(db, plant_id)
    inv = Inverter(
        plant_id=plant_id, code=body.code, expected_string_count=body.expected_string_count
    )
    db.add(inv)
    await commit_or_conflict(db, f"Inverter '{body.code}' already exists in this plant")
    await db.refresh(inv)
    return inv


@router.get("/{inverter_id}", response_model=InverterRead)
async def get_inverter(
    plant_id: uuid.UUID,
    inverter_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(get_current_user),
) -> Inverter:
    return await get_inverter_in_plant(db, plant_id, inverter_id)


@router.patch("/{inverter_id}", response_model=InverterRead)
async def update_inverter(
    plant_id: uuid.UUID,
    inverter_id: uuid.UUID,
    body: InverterUpdate,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(require_roles(UserRole.admin)),
) -> Inverter:
    inv = await get_inverter_in_plant(db, plant_id, inverter_id)
    data = body.model_dump(exclude_unset=True)
    if data.get("code") is not None:
        inv.code = data["code"]
    if data.get("expected_string_count") is not None:
        inv.expected_string_count = data["expected_string_count"]
    await commit_or_conflict(db, "Inverter code already exists in this plant")
    await db.refresh(inv)
    return inv


@router.delete("/{inverter_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_inverter(
    plant_id: uuid.UUID,
    inverter_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(require_roles(UserRole.admin)),
) -> Response:
    inv = await get_inverter_in_plant(db, plant_id, inverter_id)
    await db.delete(inv)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)

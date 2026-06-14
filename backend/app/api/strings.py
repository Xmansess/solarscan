from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    commit_or_conflict,
    get_current_user,
    get_db,
    get_inverter_in_plant,
    get_plant_or_404,
    get_string_in_plant,
    require_roles,
)
from app.core.security import Principal
from app.models import Inverter, PvString
from app.models.enums import UserRole
from app.schemas.layout import StringCreate, StringRead, StringUpdate

router = APIRouter(prefix="/plants/{plant_id}/strings", tags=["strings"])


@router.get("", response_model=list[StringRead])
async def list_strings(
    plant_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(get_current_user),
) -> list[PvString]:
    await get_plant_or_404(db, plant_id)
    rows = (
        await db.scalars(
            select(PvString)
            .join(Inverter, PvString.inverter_id == Inverter.id)
            .where(Inverter.plant_id == plant_id)
            .order_by(PvString.walk_order_index, PvString.code)
        )
    ).all()
    return list(rows)


@router.post("", response_model=StringRead, status_code=status.HTTP_201_CREATED)
async def create_string(
    plant_id: uuid.UUID,
    body: StringCreate,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(require_roles(UserRole.admin)),
) -> PvString:
    # Validates the inverter exists and belongs to this plant.
    await get_inverter_in_plant(db, plant_id, body.inverter_id)
    pv = PvString(
        inverter_id=body.inverter_id,
        code=body.code,
        tracker_code=body.tracker_code,
        expected_panel_count=body.expected_panel_count,
        walk_order_index=body.walk_order_index,
    )
    db.add(pv)
    await commit_or_conflict(db, f"String '{body.code}' already exists on this inverter")
    await db.refresh(pv)
    return pv


@router.get("/{string_id}", response_model=StringRead)
async def get_string(
    plant_id: uuid.UUID,
    string_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(get_current_user),
) -> PvString:
    return await get_string_in_plant(db, plant_id, string_id)


@router.patch("/{string_id}", response_model=StringRead)
async def update_string(
    plant_id: uuid.UUID,
    string_id: uuid.UUID,
    body: StringUpdate,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(require_roles(UserRole.admin)),
) -> PvString:
    pv = await get_string_in_plant(db, plant_id, string_id)
    data = body.model_dump(exclude_unset=True)
    for field in ("code", "tracker_code", "expected_panel_count", "walk_order_index"):
        if field in data and data[field] is not None:
            setattr(pv, field, data[field])
    await commit_or_conflict(db, "String code already exists on this inverter")
    await db.refresh(pv)
    return pv


@router.delete("/{string_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_string(
    plant_id: uuid.UUID,
    string_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(require_roles(UserRole.admin)),
) -> Response:
    pv = await get_string_in_plant(db, plant_id, string_id)
    await db.delete(pv)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)

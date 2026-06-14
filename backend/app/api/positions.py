from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    commit_or_conflict,
    get_current_user,
    get_db,
    get_plant_or_404,
    get_position_in_plant,
    get_string_in_plant,
    require_roles,
)
from app.core.security import Principal
from app.models import Inverter, Position, PvString
from app.models.enums import UserRole
from app.schemas.layout import (
    PositionCreate,
    PositionGenerateRequest,
    PositionRead,
    PositionUpdate,
)

router = APIRouter(prefix="/plants/{plant_id}/positions", tags=["positions"])


@router.get("", response_model=list[PositionRead])
async def list_positions(
    plant_id: uuid.UUID,
    string_id: uuid.UUID | None = Query(None),
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(get_current_user),
) -> list[Position]:
    await get_plant_or_404(db, plant_id)
    stmt = (
        select(Position)
        .join(PvString, Position.string_id == PvString.id)
        .join(Inverter, PvString.inverter_id == Inverter.id)
        .where(Inverter.plant_id == plant_id)
        .order_by(PvString.walk_order_index, Position.position_index)
    )
    if string_id is not None:
        stmt = stmt.where(Position.string_id == string_id)
    rows = (await db.scalars(stmt)).all()
    return list(rows)


@router.post("", response_model=PositionRead, status_code=status.HTTP_201_CREATED)
async def create_position(
    plant_id: uuid.UUID,
    body: PositionCreate,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(require_roles(UserRole.admin)),
) -> Position:
    await get_string_in_plant(db, plant_id, body.string_id)
    pos = Position(
        string_id=body.string_id,
        position_index=body.position_index,
        expected_manufacturer=body.expected_manufacturer,
        expected_model=body.expected_model,
    )
    db.add(pos)
    await commit_or_conflict(
        db, f"Position {body.position_index} already exists on this string"
    )
    await db.refresh(pos)
    return pos


@router.post(
    "/generate", response_model=list[PositionRead], status_code=status.HTTP_201_CREATED
)
async def generate_positions(
    plant_id: uuid.UUID,
    body: PositionGenerateRequest,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(require_roles(UserRole.admin)),
) -> list[Position]:
    """Create positions 1..count for a string (default count = expected_panel_count).
    Existing position indexes are left untouched."""
    pv = await get_string_in_plant(db, plant_id, body.string_id)
    count = body.count or pv.expected_panel_count
    existing = set(
        (
            await db.scalars(
                select(Position.position_index).where(Position.string_id == body.string_id)
            )
        ).all()
    )
    created: list[Position] = []
    for idx in range(1, count + 1):
        if idx in existing:
            continue
        pos = Position(
            string_id=body.string_id,
            position_index=idx,
            expected_manufacturer=body.expected_manufacturer,
            expected_model=body.expected_model,
        )
        db.add(pos)
        created.append(pos)
    await db.commit()
    for pos in created:
        await db.refresh(pos)
    return created


@router.get("/{position_id}", response_model=PositionRead)
async def get_position(
    plant_id: uuid.UUID,
    position_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(get_current_user),
) -> Position:
    return await get_position_in_plant(db, plant_id, position_id)


@router.patch("/{position_id}", response_model=PositionRead)
async def update_position(
    plant_id: uuid.UUID,
    position_id: uuid.UUID,
    body: PositionUpdate,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(require_roles(UserRole.admin)),
) -> Position:
    pos = await get_position_in_plant(db, plant_id, position_id)
    data = body.model_dump(exclude_unset=True)
    if "expected_manufacturer" in data:
        pos.expected_manufacturer = data["expected_manufacturer"]
    if "expected_model" in data:
        pos.expected_model = data["expected_model"]
    await db.commit()
    await db.refresh(pos)
    return pos


@router.delete("/{position_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_position(
    plant_id: uuid.UUID,
    position_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(require_roles(UserRole.admin)),
) -> Response:
    pos = await get_position_in_plant(db, plant_id, position_id)
    await db.delete(pos)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)

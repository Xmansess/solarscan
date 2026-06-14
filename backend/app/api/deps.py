"""Shared API dependencies and small fetch/commit helpers."""
from __future__ import annotations

import uuid

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import Principal, get_current_user, require_roles
from app.models import Inverter, Plant, Position, PvString

__all__ = [
    "get_db",
    "get_current_user",
    "require_roles",
    "Principal",
    "fetch_or_404",
    "commit_or_conflict",
    "get_plant_or_404",
    "get_inverter_in_plant",
    "get_string_in_plant",
    "get_position_in_plant",
]


async def fetch_or_404(db: AsyncSession, model, pk, name: str):
    obj = await db.get(model, pk)
    if obj is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{name} not found")
    return obj


async def commit_or_conflict(db: AsyncSession, detail: str) -> None:
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, detail)


async def get_plant_or_404(db: AsyncSession, plant_id: uuid.UUID) -> Plant:
    return await fetch_or_404(db, Plant, plant_id, "Plant")


async def get_inverter_in_plant(
    db: AsyncSession, plant_id: uuid.UUID, inverter_id: uuid.UUID
) -> Inverter:
    inv = await db.get(Inverter, inverter_id)
    if inv is None or inv.plant_id != plant_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Inverter not found")
    return inv


async def get_string_in_plant(
    db: AsyncSession, plant_id: uuid.UUID, string_id: uuid.UUID
) -> PvString:
    pv = await db.get(PvString, string_id)
    if pv is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "String not found")
    await get_inverter_in_plant(db, plant_id, pv.inverter_id)
    return pv


async def get_position_in_plant(
    db: AsyncSession, plant_id: uuid.UUID, position_id: uuid.UUID
) -> Position:
    pos = await db.get(Position, position_id)
    if pos is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Position not found")
    await get_string_in_plant(db, plant_id, pos.string_id)
    return pos

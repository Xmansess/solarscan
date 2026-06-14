from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import commit_or_conflict, get_current_user, get_db, get_plant_or_404, require_roles
from app.core.security import Principal
from app.models import Plant
from app.models.enums import UserRole
from app.schemas.plant import PlantCreate, PlantRead, PlantUpdate, to_plant_read
from app.services.geo import latlon_from_point, point_from_latlon
from app.services.naming import merge_naming_convention

router = APIRouter(prefix="/plants", tags=["plants"])


@router.post("", response_model=PlantRead, status_code=status.HTTP_201_CREATED)
async def create_plant(
    body: PlantCreate,
    db: AsyncSession = Depends(get_db),
    user: Principal = Depends(require_roles(UserRole.admin)),
) -> PlantRead:
    if await db.scalar(select(Plant).where(Plant.code == body.code)):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Plant code '{body.code}' already exists")
    plant = Plant(
        name=body.name,
        code=body.code,
        timezone=body.timezone,
        naming_convention=merge_naming_convention(body.naming_convention),
        location_geo=point_from_latlon(body.latitude, body.longitude),
        created_by=user.user_id,
    )
    db.add(plant)
    await commit_or_conflict(db, f"Plant code '{body.code}' already exists")
    await db.refresh(plant)
    return to_plant_read(plant)


@router.get("", response_model=list[PlantRead])
async def list_plants(
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(get_current_user),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> list[PlantRead]:
    rows = (
        await db.scalars(
            select(Plant).order_by(Plant.created_at.desc()).limit(limit).offset(offset)
        )
    ).all()
    return [to_plant_read(p) for p in rows]


@router.get("/{plant_id}", response_model=PlantRead)
async def get_plant(
    plant_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(get_current_user),
) -> PlantRead:
    plant = await get_plant_or_404(db, plant_id)
    return to_plant_read(plant)


@router.patch("/{plant_id}", response_model=PlantRead)
async def update_plant(
    plant_id: uuid.UUID,
    body: PlantUpdate,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(require_roles(UserRole.admin, UserRole.site_lead)),
) -> PlantRead:
    plant = await get_plant_or_404(db, plant_id)
    data = body.model_dump(exclude_unset=True)
    if data.get("name") is not None:
        plant.name = data["name"]
    if data.get("timezone") is not None:
        plant.timezone = data["timezone"]
    if data.get("naming_convention") is not None:
        plant.naming_convention = merge_naming_convention(data["naming_convention"])
    if "latitude" in data or "longitude" in data:
        cur_lat, cur_lon = latlon_from_point(plant.location_geo)
        lat = data.get("latitude", cur_lat)
        lon = data.get("longitude", cur_lon)
        plant.location_geo = point_from_latlon(
            lat if lat is not None else cur_lat,
            lon if lon is not None else cur_lon,
        )
    await db.commit()
    await db.refresh(plant)
    return to_plant_read(plant)

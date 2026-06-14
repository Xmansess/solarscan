from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.services.geo import latlon_from_point


class PlantCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    code: str = Field(..., min_length=1, max_length=50, pattern=r"^[A-Za-z0-9_-]+$")
    timezone: str = "UTC"
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    naming_convention: dict | None = None


class PlantUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=200)
    timezone: str | None = None
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    naming_convention: dict | None = None


class PlantRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    code: str
    timezone: str
    latitude: float | None = None
    longitude: float | None = None
    naming_convention: dict
    created_by: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime


def to_plant_read(plant) -> PlantRead:
    lat, lon = latlon_from_point(plant.location_geo)
    return PlantRead(
        id=plant.id,
        name=plant.name,
        code=plant.code,
        timezone=plant.timezone,
        latitude=lat,
        longitude=lon,
        naming_convention=plant.naming_convention,
        created_by=plant.created_by,
        created_at=plant.created_at,
        updated_at=plant.updated_at,
    )

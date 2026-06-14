from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ManifestCreate(BaseModel):
    pallet_code: str | None = Field(None, max_length=80)
    manufacturer: str | None = None
    model: str | None = None
    serials: list[str] = Field(default_factory=list)
    received_at: datetime | None = None


class ManifestRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    plant_id: uuid.UUID
    pallet_code: str | None = None
    manufacturer: str | None = None
    model: str | None = None
    serials: list = Field(default_factory=list)
    received_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ExceptionCreate(BaseModel):
    scan_id: uuid.UUID | None = None
    reason_code: str = Field(..., min_length=1, max_length=60)
    comment: str | None = None
    photo_refs: list[str] = Field(default_factory=list)


class ExceptionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    plant_id: uuid.UUID
    scan_id: uuid.UUID | None = None
    reason_code: str
    comment: str | None = None
    photo_refs: list = Field(default_factory=list)
    resolved: bool
    created_at: datetime
    updated_at: datetime


class ExceptionUpdate(BaseModel):
    resolved: bool | None = None
    comment: str | None = None

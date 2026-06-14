from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import SignOffScope


class SignOffCreate(BaseModel):
    scope: SignOffScope = SignOffScope.plant
    scope_ref: str | None = None


class SignOffRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    plant_id: uuid.UUID
    scope: SignOffScope
    scope_ref: str | None = None
    signed_by: uuid.UUID | None = None
    signed_at: datetime
    attestation_hash: str | None = None
    created_at: datetime


class RecomputeResult(BaseModel):
    created: int
    by_type: dict

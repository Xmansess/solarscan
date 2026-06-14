from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator

from app.models.enums import AnomalyStatus, AnomalyType, Severity


class AnomalyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    plant_id: uuid.UUID
    scan_id: uuid.UUID | None = None
    type: AnomalyType
    severity: Severity
    status: AnomalyStatus
    detail: dict
    detected_at: datetime
    resolved_at: datetime | None = None
    resolved_by: uuid.UUID | None = None
    resolution_note: str | None = None
    created_at: datetime
    updated_at: datetime


class AnomalyResolve(BaseModel):
    status: AnomalyStatus
    resolution_note: str | None = None

    @field_validator("status")
    @classmethod
    def _must_close(cls, value: AnomalyStatus) -> AnomalyStatus:
        if value not in (AnomalyStatus.resolved, AnomalyStatus.accepted):
            raise ValueError("status must be 'resolved' or 'accepted'")
        return value

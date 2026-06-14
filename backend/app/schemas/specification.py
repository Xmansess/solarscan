from __future__ import annotations

import re
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PanelManufacturerRule(BaseModel):
    manufacturer: str = Field(..., min_length=1)
    model: str = Field(..., min_length=1)
    allowed_sn_regex: str = Field(..., min_length=1)
    batch_prefix_rules: dict | None = None

    @field_validator("allowed_sn_regex")
    @classmethod
    def _validate_regex(cls, value: str) -> str:
        try:
            re.compile(value)
        except re.error as exc:
            raise ValueError(f"invalid regex: {exc}") from exc
        return value


class SpecificationCreate(BaseModel):
    expected_panels_per_string: int = Field(26, ge=10, le=40)
    expected_strings_per_inverter: int = Field(..., ge=1)
    expected_inverters: int = Field(..., ge=1)
    panel_manufacturers: list[PanelManufacturerRule] = Field(..., min_length=1)
    tracker_to_strings_map: dict[str, list[str]] = Field(default_factory=dict)
    notes: str | None = None
    effective_from: datetime | None = None


class SpecificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    plant_id: uuid.UUID
    version: int
    effective_from: datetime
    expected_panels_per_string: int
    expected_strings_per_inverter: int
    expected_inverters: int
    expected_total_panels: int
    panel_manufacturers: list[dict]
    tracker_to_strings_map: dict
    notes: str | None = None
    created_at: datetime
    updated_at: datetime

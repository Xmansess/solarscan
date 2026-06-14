"""Schemas for the plant layout entities: Inverter, String, Position."""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# --- Inverter ---------------------------------------------------------------
class InverterCreate(BaseModel):
    code: str = Field(..., min_length=1, max_length=50)
    expected_string_count: int = Field(0, ge=0)


class InverterUpdate(BaseModel):
    code: str | None = Field(None, min_length=1, max_length=50)
    expected_string_count: int | None = Field(None, ge=0)


class InverterRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    plant_id: uuid.UUID
    code: str
    expected_string_count: int
    created_at: datetime
    updated_at: datetime


# --- String -----------------------------------------------------------------
class StringCreate(BaseModel):
    inverter_id: uuid.UUID
    code: str = Field(..., min_length=1, max_length=50)
    tracker_code: str | None = Field(None, max_length=50)
    expected_panel_count: int = Field(26, ge=1, le=100)
    walk_order_index: int = Field(0, ge=0)


class StringUpdate(BaseModel):
    code: str | None = Field(None, min_length=1, max_length=50)
    tracker_code: str | None = Field(None, max_length=50)
    expected_panel_count: int | None = Field(None, ge=1, le=100)
    walk_order_index: int | None = Field(None, ge=0)


class StringRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    inverter_id: uuid.UUID
    code: str
    tracker_code: str | None = None
    expected_panel_count: int
    walk_order_index: int
    created_at: datetime
    updated_at: datetime


# --- Position ----------------------------------------------------------------
class PositionCreate(BaseModel):
    string_id: uuid.UUID
    position_index: int = Field(..., ge=1)
    expected_manufacturer: str | None = None
    expected_model: str | None = None


class PositionUpdate(BaseModel):
    expected_manufacturer: str | None = None
    expected_model: str | None = None


class PositionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    string_id: uuid.UUID
    position_index: int
    expected_manufacturer: str | None = None
    expected_model: str | None = None
    created_at: datetime
    updated_at: datetime


class PositionGenerateRequest(BaseModel):
    """Auto-create positions 1..count for a string (count defaults to the
    string's expected_panel_count)."""

    string_id: uuid.UUID
    count: int | None = Field(None, ge=1, le=100)
    expected_manufacturer: str | None = None
    expected_model: str | None = None

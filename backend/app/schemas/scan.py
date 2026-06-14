from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import AnomalyType, EntryMethod, ScanStatus, Severity


class PositionRef(BaseModel):
    """Layout coordinates for a scan, by code (resolved to a Position server-side)."""

    inverter: str
    string: str
    position: int = Field(..., ge=1)


class ScanInput(BaseModel):
    """A single scan, used by both the single and bulk endpoints. ``client_id`` is
    the device-generated idempotency key for offline sync."""

    client_id: uuid.UUID | None = None
    position_ref: PositionRef | None = None
    serial: str = Field(..., min_length=1, max_length=128)
    manufacturer: str | None = None
    model: str | None = None
    status: ScanStatus = ScanStatus.installed
    entry_method: EntryMethod = EntryMethod.bluetooth
    scanned_at: datetime | None = None
    device_id: str | None = None
    app_version: str | None = None
    gps_lat: float | None = Field(None, ge=-90, le=90)
    gps_lon: float | None = Field(None, ge=-180, le=180)
    gps_accuracy_m: float | None = None
    photo_refs: list[str] = Field(default_factory=list)
    raw_payload: str | None = None


class BulkScanRequest(BaseModel):
    scans: list[ScanInput] = Field(..., min_length=1, max_length=500)


class AnomalyBrief(BaseModel):
    id: uuid.UUID | None = None
    type: AnomalyType
    severity: Severity
    detail: dict = Field(default_factory=dict)


class ScanResultRead(BaseModel):
    """Per-scan ingest outcome. ``accepted`` means persisted; ``blocked`` means an
    error-severity anomaly was detected (the mobile client blocks at capture, the
    server records the scan and flags it)."""

    client_id: uuid.UUID | None = None
    scan_id: uuid.UUID
    accepted: bool
    idempotent: bool
    blocked: bool
    status: str  # "created" | "duplicate"
    anomalies: list[AnomalyBrief] = Field(default_factory=list)
    warnings: list[AnomalyBrief] = Field(default_factory=list)


class BulkScanResponse(BaseModel):
    results: list[ScanResultRead]
    accepted: int
    anomalies_created: int


class ScanRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    plant_id: uuid.UUID
    position_id: uuid.UUID | None = None
    serial: str
    manufacturer: str | None = None
    model: str | None = None
    status: ScanStatus
    scanned_at: datetime
    scanned_by: uuid.UUID | None = None
    device_id: str | None = None
    app_version: str | None = None
    gps_lat: float | None = None
    gps_lon: float | None = None
    gps_accuracy_m: float | None = None
    entry_method: EntryMethod
    photo_refs: list = Field(default_factory=list)
    client_id: uuid.UUID | None = None
    previous_scan_id: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime


class ScanUpdate(BaseModel):
    status: ScanStatus | None = None
    manufacturer: str | None = None
    model: str | None = None
    previous_scan_id: uuid.UUID | None = None

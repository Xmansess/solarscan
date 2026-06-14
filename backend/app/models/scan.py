from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin, str_enum
from app.models.enums import EntryMethod, ScanStatus


class ModuleScan(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "module_scans"

    plant_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("plants.id", ondelete="CASCADE"), index=True, nullable=False
    )
    # Nullable until the scan is placed at a known layout position (free-mode / unmapped scans).
    position_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("positions.id", ondelete="SET NULL"), index=True
    )
    serial: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    manufacturer: Mapped[str | None] = mapped_column(String(120))
    model: Mapped[str | None] = mapped_column(String(120))
    status: Mapped[ScanStatus] = mapped_column(
        str_enum(ScanStatus), default=ScanStatus.installed, nullable=False
    )

    scanned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    scanned_by: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    device_id: Mapped[str | None] = mapped_column(String(120))
    app_version: Mapped[str | None] = mapped_column(String(40))

    gps_lat: Mapped[float | None] = mapped_column(Float)
    gps_lon: Mapped[float | None] = mapped_column(Float)
    gps_accuracy_m: Mapped[float | None] = mapped_column(Float)

    entry_method: Mapped[EntryMethod] = mapped_column(
        str_enum(EntryMethod), default=EntryMethod.bluetooth, nullable=False
    )
    photo_refs: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    raw_payload: Mapped[str | None] = mapped_column(Text)
    previous_scan_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("module_scans.id", ondelete="SET NULL")
    )

    # Device-generated idempotency key for offline sync (unique; many NULLs allowed).
    client_id: Mapped[uuid.UUID | None] = mapped_column(PGUUID(as_uuid=True), unique=True, index=True)
    sync_token: Mapped[str | None] = mapped_column(String(64))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

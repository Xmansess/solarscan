from __future__ import annotations

import uuid

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class ScanException(UUIDMixin, TimestampMixin, Base):
    """A one-off operational exception flagged by a field tech (§4.1 Exception)."""

    __tablename__ = "scan_exceptions"

    plant_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("plants.id", ondelete="CASCADE"), index=True, nullable=False
    )
    scan_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("module_scans.id", ondelete="SET NULL"), index=True
    )
    reason_code: Mapped[str] = mapped_column(String(60), nullable=False)
    comment: Mapped[str | None] = mapped_column(Text)
    photo_refs: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

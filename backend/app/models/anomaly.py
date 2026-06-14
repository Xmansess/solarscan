from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin, str_enum
from app.models.enums import AnomalyStatus, AnomalyType, Severity


class Anomaly(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "anomalies"

    plant_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("plants.id", ondelete="CASCADE"), index=True, nullable=False
    )
    # Nullable: some anomalies are scan-less (e.g. missing_position, empty_string).
    scan_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("module_scans.id", ondelete="SET NULL"), index=True
    )
    type: Mapped[AnomalyType] = mapped_column(str_enum(AnomalyType), nullable=False)
    severity: Mapped[Severity] = mapped_column(str_enum(Severity), nullable=False)
    status: Mapped[AnomalyStatus] = mapped_column(
        str_enum(AnomalyStatus), default=AnomalyStatus.open, index=True, nullable=False
    )
    detail: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolved_by: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    resolution_note: Mapped[str | None] = mapped_column(Text)

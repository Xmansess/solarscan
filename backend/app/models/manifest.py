from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class ShipmentManifest(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "shipment_manifests"

    plant_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("plants.id", ondelete="CASCADE"), index=True, nullable=False
    )
    pallet_code: Mapped[str | None] = mapped_column(String(80))
    manufacturer: Mapped[str | None] = mapped_column(String(120))
    model: Mapped[str | None] = mapped_column(String(120))
    serials: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

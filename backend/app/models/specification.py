from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.plant import Plant


class PlantSpecification(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "plant_specifications"
    __table_args__ = (
        UniqueConstraint("plant_id", "version", name="uq_plant_specifications_plant_version"),
    )

    plant_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("plants.id", ondelete="CASCADE"), index=True, nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    effective_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    expected_panels_per_string: Mapped[int] = mapped_column(Integer, default=26, nullable=False)
    expected_strings_per_inverter: Mapped[int] = mapped_column(Integer, nullable=False)
    expected_inverters: Mapped[int] = mapped_column(Integer, nullable=False)
    # Stored product (panels_per_string * strings_per_inverter * inverters). P-01 reconciles
    # against the sum of per-string expected_panel_count once a layout is imported (decision #2).
    expected_total_panels: Mapped[int] = mapped_column(Integer, nullable=False)

    # Each entry: {manufacturer, model, allowed_sn_regex, batch_prefix_rules?}
    panel_manufacturers: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    # {"T86": ["INV1/STR1", "INV1/STR2", ...], ...}
    tracker_to_strings_map: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)

    plant: Mapped["Plant"] = relationship("Plant", back_populates="specifications")

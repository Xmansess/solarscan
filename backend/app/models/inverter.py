from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.plant import Plant
    from app.models.pvstring import PvString


class Inverter(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "inverters"
    __table_args__ = (
        UniqueConstraint("plant_id", "code", name="uq_inverters_plant_code"),
    )

    plant_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("plants.id", ondelete="CASCADE"), index=True, nullable=False
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    expected_string_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    plant: Mapped["Plant"] = relationship("Plant", back_populates="inverters")
    strings: Mapped[list["PvString"]] = relationship(
        "PvString",
        back_populates="inverter",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

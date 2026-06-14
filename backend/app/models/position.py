from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.pvstring import PvString


class Position(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "positions"
    __table_args__ = (
        UniqueConstraint("string_id", "position_index", name="uq_positions_string_index"),
    )

    string_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("strings.id", ondelete="CASCADE"), index=True, nullable=False
    )
    position_index: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-based
    expected_manufacturer: Mapped[str | None] = mapped_column(String(120))
    expected_model: Mapped[str | None] = mapped_column(String(120))

    string: Mapped["PvString"] = relationship("PvString", back_populates="positions")

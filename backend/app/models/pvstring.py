from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.inverter import Inverter
    from app.models.position import Position


class PvString(UUIDMixin, TimestampMixin, Base):
    """A series of panels. Named ``PvString`` (table ``strings``) to avoid the
    reserved-word collision with ``String`` in Python/Kotlin/SQL."""

    __tablename__ = "strings"
    __table_args__ = (
        UniqueConstraint("inverter_id", "code", name="uq_strings_inverter_code"),
    )

    inverter_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("inverters.id", ondelete="CASCADE"), index=True, nullable=False
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    tracker_code: Mapped[str | None] = mapped_column(String(50), index=True)
    expected_panel_count: Mapped[int] = mapped_column(Integer, default=26, nullable=False)
    walk_order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    inverter: Mapped["Inverter"] = relationship("Inverter", back_populates="strings")
    positions: Mapped[list["Position"]] = relationship(
        "Position",
        back_populates="string",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from geoalchemy2 import Geometry, WKBElement
from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.inverter import Inverter
    from app.models.specification import PlantSpecification


class Plant(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "plants"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    code: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    location_geo: Mapped[WKBElement | None] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=False), nullable=True
    )
    timezone: Mapped[str] = mapped_column(String(64), default="UTC", nullable=False)
    naming_convention: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    specifications: Mapped[list["PlantSpecification"]] = relationship(
        "PlantSpecification",
        back_populates="plant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="PlantSpecification.version",
    )
    inverters: Mapped[list["Inverter"]] = relationship(
        "Inverter",
        back_populates="plant",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

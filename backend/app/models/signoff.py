from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin, str_enum
from app.models.enums import SignOffScope


class SignOff(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "signoffs"

    plant_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("plants.id", ondelete="CASCADE"), index=True, nullable=False
    )
    scope: Mapped[SignOffScope] = mapped_column(str_enum(SignOffScope), nullable=False)
    scope_ref_id: Mapped[str | None] = mapped_column(String(120))
    signed_by: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    signed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    attestation_hash: Mapped[str | None] = mapped_column(String(64))

    @property
    def scope_ref(self) -> str | None:
        """Alias exposing scope_ref_id under the API field name."""
        return self.scope_ref_id

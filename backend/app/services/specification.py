"""Plant specification versioning and derived-field computation."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import PlantSpecification
from app.schemas.specification import SpecificationCreate


def compute_expected_total_panels(
    panels_per_string: int, strings_per_inverter: int, inverters: int
) -> int:
    """Stored headline total (the simple product). The plant-level count check
    (P-01, Milestone 5) reconciles against the sum of per-string expected counts."""
    return panels_per_string * strings_per_inverter * inverters


async def create_specification(
    db: AsyncSession, plant_id: uuid.UUID, data: SpecificationCreate
) -> PlantSpecification:
    current_max = await db.scalar(
        select(func.max(PlantSpecification.version)).where(
            PlantSpecification.plant_id == plant_id
        )
    )
    version = (current_max or 0) + 1
    spec = PlantSpecification(
        plant_id=plant_id,
        version=version,
        expected_panels_per_string=data.expected_panels_per_string,
        expected_strings_per_inverter=data.expected_strings_per_inverter,
        expected_inverters=data.expected_inverters,
        expected_total_panels=compute_expected_total_panels(
            data.expected_panels_per_string,
            data.expected_strings_per_inverter,
            data.expected_inverters,
        ),
        panel_manufacturers=[r.model_dump() for r in data.panel_manufacturers],
        tracker_to_strings_map=data.tracker_to_strings_map,
        notes=data.notes,
    )
    if data.effective_from is not None:
        spec.effective_from = data.effective_from
    db.add(spec)
    await db.flush()
    await db.refresh(spec)
    return spec


async def get_current_specification(
    db: AsyncSession, plant_id: uuid.UUID
) -> PlantSpecification | None:
    """Highest-version spec whose ``effective_from`` has passed; falls back to the
    highest version overall if every version is future-dated."""
    now = datetime.now(timezone.utc)
    spec = await db.scalar(
        select(PlantSpecification)
        .where(
            PlantSpecification.plant_id == plant_id,
            PlantSpecification.effective_from <= now,
        )
        .order_by(PlantSpecification.version.desc())
        .limit(1)
    )
    if spec is None:
        spec = await db.scalar(
            select(PlantSpecification)
            .where(PlantSpecification.plant_id == plant_id)
            .order_by(PlantSpecification.version.desc())
            .limit(1)
        )
    return spec

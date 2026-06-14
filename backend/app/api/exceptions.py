from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db, get_plant_or_404, require_roles
from app.core.security import Principal
from app.models import ModuleScan, ScanException
from app.models.enums import UserRole
from app.schemas.exception import ExceptionCreate, ExceptionRead, ExceptionUpdate

router = APIRouter(prefix="/plants/{plant_id}/exceptions", tags=["exceptions"])

SCANNER_ROLES = (UserRole.admin, UserRole.site_lead, UserRole.technician)


@router.get("", response_model=list[ExceptionRead])
async def list_exceptions(
    plant_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(get_current_user),
) -> list[ScanException]:
    await get_plant_or_404(db, plant_id)
    rows = await db.scalars(
        select(ScanException)
        .where(ScanException.plant_id == plant_id)
        .order_by(ScanException.created_at.desc())
    )
    return list(rows.all())


@router.post("", response_model=ExceptionRead, status_code=status.HTTP_201_CREATED)
async def create_exception(
    plant_id: uuid.UUID,
    body: ExceptionCreate,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(require_roles(*SCANNER_ROLES)),
) -> ScanException:
    await get_plant_or_404(db, plant_id)
    if body.scan_id is not None:
        scan = await db.get(ModuleScan, body.scan_id)
        if scan is None or scan.plant_id != plant_id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Scan not found in this plant")
    exc = ScanException(
        plant_id=plant_id,
        scan_id=body.scan_id,
        reason_code=body.reason_code,
        comment=body.comment,
        photo_refs=body.photo_refs or [],
    )
    db.add(exc)
    await db.commit()
    await db.refresh(exc)
    return exc


@router.patch("/{exception_id}", response_model=ExceptionRead)
async def update_exception(
    plant_id: uuid.UUID,
    exception_id: uuid.UUID,
    body: ExceptionUpdate,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(require_roles(*SCANNER_ROLES)),
) -> ScanException:
    exc = await db.get(ScanException, exception_id)
    if exc is None or exc.plant_id != plant_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Exception not found")
    data = body.model_dump(exclude_unset=True)
    if "resolved" in data and data["resolved"] is not None:
        exc.resolved = data["resolved"]
    if "comment" in data and data["comment"] is not None:
        exc.comment = data["comment"]
    await db.commit()
    await db.refresh(exc)
    return exc

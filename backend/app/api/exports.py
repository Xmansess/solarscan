from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db, get_plant_or_404, require_roles
from app.core.security import Principal
from app.models.enums import UserRole
from app.schemas.export import ColumnStyle, ExportFormat, ExportScope, FileType
from app.services import exports as export_svc
from app.services.imports import apply_import, parse_block, parse_flat

router = APIRouter(prefix="/plants/{plant_id}", tags=["exports"])


async def _build_export(db, plant, fmt, scope, scope_ref, column_style, omit_missing,
                        include_blank_separator):
    if fmt == ExportFormat.block:
        strings = await export_svc.load_strings_for_export(db, plant.id, scope.value, scope_ref)
        return export_svc.render_block_csv(
            strings, omit_missing=omit_missing, include_blank_separator=include_blank_separator
        )
    rows = await export_svc.load_flat_rows(
        db, plant.id, scope=scope.value, scope_ref=scope_ref, column_style=column_style.value
    )
    return export_svc.render_flat_csv(rows)


@router.get("/export")
async def export_plant(
    plant_id: uuid.UUID,
    format: ExportFormat = ExportFormat.block,
    filetype: FileType = FileType.csv,
    scope: ExportScope = ExportScope.plant,
    scope_ref: str | None = None,
    column_style: ColumnStyle = ColumnStyle.full,
    omit_missing: bool = False,
    include_missing: bool = False,
    include_blank_separator: bool = False,
    manifest: bool = Query(False, description="Return the export manifest JSON instead of the file"),
    db: AsyncSession = Depends(get_db),
    user: Principal = Depends(get_current_user),
):
    plant = await get_plant_or_404(db, plant_id)
    if scope == ExportScope.section:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "section scope is not yet supported")
    if scope == ExportScope.inverter and not scope_ref:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "scope=inverter requires scope_ref")

    data = await _build_export(
        db, plant, format, scope, scope_ref, column_style, omit_missing, include_blank_separator
    )

    if filetype == FileType.xlsx:
        from app.services import exports_xlsx

        data = exports_xlsx.csv_export_to_xlsx(
            export_format=format.value, csv_bytes=data, striped=True
        )
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        extension = "xlsx"
    else:
        media_type = "text/csv; charset=utf-8"
        extension = "csv"

    options = {
        "format": format.value, "filetype": filetype.value, "scope": scope.value,
        "scope_ref": scope_ref, "column_style": column_style.value,
        "omit_missing": omit_missing, "include_missing": include_missing,
        "include_blank_separator": include_blank_separator,
    }
    if manifest:
        manifest_doc = await export_svc.build_manifest(
            db, plant, scope=scope.value, scope_ref=scope_ref, export_format=format.value,
            filetype=filetype.value, options=options, generated_by=user.email, data=data,
        )
        return JSONResponse(manifest_doc)

    filename = f"{plant.code}_{format.value}.{extension}"
    return Response(
        content=data,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Export-SHA256": export_svc.sha256_hex(data),
        },
    )


@router.get("/export/anomalies")
async def export_anomalies(
    plant_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(get_current_user),
):
    plant = await get_plant_or_404(db, plant_id)
    data = await export_svc.render_anomalies_csv(db, plant.id)
    return Response(
        content=data,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{plant.code}_anomalies.csv"',
            "X-Export-SHA256": export_svc.sha256_hex(data),
        },
    )


@router.post("/import")
async def import_export(
    plant_id: uuid.UUID,
    format: ExportFormat = ExportFormat.block,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    _: Principal = Depends(require_roles(UserRole.admin, UserRole.site_lead)),
):
    plant = await get_plant_or_404(db, plant_id)
    content = await file.read()
    entries = parse_block(content) if format == ExportFormat.block else parse_flat(content)
    result = await apply_import(db, plant, entries)
    await db.commit()
    return {"entries_parsed": len(entries), **result}

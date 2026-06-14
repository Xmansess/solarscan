"""CSV export renderers (PRD §8, §14). Byte-exact: UTF-8, CRLF line endings.

The block format is the client deliverable and is the lossless round-trip basis
(§14.5). The flat format is the machine-readable one-row-per-scan export.
"""
from __future__ import annotations

import csv
import hashlib
import io
import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Anomaly, Inverter, ModuleScan, Plant, Position, PvString, User
from app.models.enums import AnomalyStatus
from app.services.specification import get_current_specification

CRLF = "\r\n"

FLAT_HEADERS = [
    "Inverter", "String", "Tracker", "Position", "Serial Number", "Manufacturer",
    "Model", "Status", "Scanned At", "Scanned By", "Entry Method", "GPS Lat",
    "GPS Lon", "Photo URLs", "Anomalies",
]

ANOMALY_HEADERS = [
    "Anomaly ID", "Type", "Severity", "Detected At", "Inverter", "String", "Tracker",
    "Position", "Serial Number", "Detail", "Resolution Status", "Resolved By",
    "Resolved At", "Resolution Note",
]


def _num(code: str | None) -> int:
    match = re.search(r"(\d+)$", code or "")
    return int(match.group(1)) if match else 0


def _fmt_dt(value: datetime | None) -> str:
    if value is None:
        return ""
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _fmt_gps(value: float | None) -> str:
    return f"{value:.6f}" if value is not None else ""


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --- Block format -----------------------------------------------------------
@dataclass
class StringExport:
    inverter_code: str
    string_code: str
    tracker_code: str | None
    expected_panel_count: int
    serials: dict[int, str] = field(default_factory=dict)  # position_index -> serial


async def load_strings_for_export(
    db: AsyncSession, plant_id, scope: str, scope_ref: str | None
) -> list[StringExport]:
    stmt = (
        select(PvString, Inverter.code)
        .join(Inverter, PvString.inverter_id == Inverter.id)
        .where(Inverter.plant_id == plant_id)
    )
    if scope == "inverter" and scope_ref:
        stmt = stmt.where(Inverter.code == scope_ref)
    stmt = stmt.order_by(PvString.walk_order_index, Inverter.code, PvString.code)
    rows = (await db.execute(stmt)).all()

    result: list[StringExport] = []
    for pv, inv_code in rows:
        serial_rows = (
            await db.execute(
                select(Position.position_index, ModuleScan.serial)
                .join(
                    ModuleScan,
                    and_(
                        ModuleScan.position_id == Position.id,
                        ModuleScan.deleted_at.is_(None),
                    ),
                )
                .where(Position.string_id == pv.id)
            )
        ).all()
        result.append(
            StringExport(
                inverter_code=inv_code,
                string_code=pv.code,
                tracker_code=pv.tracker_code,
                expected_panel_count=pv.expected_panel_count,
                serials={idx: serial for idx, serial in serial_rows},
            )
        )
    return result


def render_block_csv(
    strings: list[StringExport],
    *,
    omit_missing: bool = False,
    include_blank_separator: bool = False,
) -> bytes:
    lines: list[str] = []
    for s in strings:
        lines.append(f"{s.inverter_code}/{s.string_code},{s.tracker_code or ''}")
        lines.append(",PV ModuleSN")
        for idx in range(1, s.expected_panel_count + 1):
            serial = s.serials.get(idx)
            if serial is None and omit_missing:
                continue
            lines.append(f"{idx},{serial or ''}")
        if include_blank_separator:
            lines.append("")
    if not lines:
        return b""
    return (CRLF.join(lines) + CRLF).encode("utf-8")


# --- Flat format ------------------------------------------------------------
def _style(code: str | None, column_style: str) -> str:
    if code is None:
        return ""
    return str(_num(code)) if column_style == "numeric" else code


async def load_flat_rows(
    db: AsyncSession, plant_id, *, scope: str, scope_ref: str | None, column_style: str
) -> list[list[str]]:
    anomaly_rows = (
        await db.execute(
            select(Anomaly.scan_id, Anomaly.type).where(Anomaly.plant_id == plant_id)
        )
    ).all()
    by_scan: dict = defaultdict(list)
    for scan_id, atype in anomaly_rows:
        if scan_id is not None:
            by_scan[scan_id].append(atype.value)

    stmt = (
        select(
            ModuleScan,
            Position.position_index,
            PvString.code,
            PvString.tracker_code,
            Inverter.code,
            User.email,
        )
        .select_from(ModuleScan)
        .outerjoin(Position, ModuleScan.position_id == Position.id)
        .outerjoin(PvString, Position.string_id == PvString.id)
        .outerjoin(Inverter, PvString.inverter_id == Inverter.id)
        .outerjoin(User, ModuleScan.scanned_by == User.id)
        .where(ModuleScan.plant_id == plant_id, ModuleScan.deleted_at.is_(None))
    )
    if scope == "inverter" and scope_ref:
        stmt = stmt.where(Inverter.code == scope_ref)

    rows: list[list[str]] = []
    for scan, pos_idx, str_code, tracker, inv_code, email in (await db.execute(stmt)).all():
        anomalies = ",".join(sorted(by_scan.get(scan.id, [])))
        rows.append([
            _style(inv_code, column_style),
            _style(str_code, column_style),
            tracker or "",
            str(pos_idx) if pos_idx is not None else "",
            scan.serial,
            scan.manufacturer or "",
            scan.model or "",
            scan.status.value,
            _fmt_dt(scan.scanned_at),
            email or "",
            scan.entry_method.value,
            _fmt_gps(scan.gps_lat),
            _fmt_gps(scan.gps_lon),
            " ".join(scan.photo_refs or []),
            anomalies,
        ])

    rows.sort(
        key=lambda r: (
            _num(r[0]) if r[0] else 10**9,
            _num(r[1]) if r[1] else 10**9,
            int(r[3]) if r[3] else 10**9,
        )
    )
    return rows


def render_flat_csv(rows: list[list[str]]) -> bytes:
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator=CRLF, quoting=csv.QUOTE_MINIMAL)
    writer.writerow(FLAT_HEADERS)
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


async def render_anomalies_csv(db: AsyncSession, plant_id) -> bytes:
    stmt = (
        select(
            Anomaly,
            Inverter.code,
            PvString.code,
            PvString.tracker_code,
            Position.position_index,
            ModuleScan.serial,
            User.email,
        )
        .select_from(Anomaly)
        .outerjoin(ModuleScan, Anomaly.scan_id == ModuleScan.id)
        .outerjoin(Position, ModuleScan.position_id == Position.id)
        .outerjoin(PvString, Position.string_id == PvString.id)
        .outerjoin(Inverter, PvString.inverter_id == Inverter.id)
        .outerjoin(User, Anomaly.resolved_by == User.id)
        .where(Anomaly.plant_id == plant_id)
        .order_by(Anomaly.detected_at)
    )
    import json

    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator=CRLF, quoting=csv.QUOTE_MINIMAL)
    writer.writerow(ANOMALY_HEADERS)
    for anomaly, inv, strc, tracker, pos_idx, serial, resolver in (await db.execute(stmt)).all():
        writer.writerow([
            str(anomaly.id), anomaly.type.value, anomaly.severity.value,
            _fmt_dt(anomaly.detected_at), inv or "", strc or "", tracker or "",
            str(pos_idx) if pos_idx is not None else "", serial or "",
            json.dumps(anomaly.detail, separators=(",", ":")),
            anomaly.status.value, resolver or "", _fmt_dt(anomaly.resolved_at),
            anomaly.resolution_note or "",
        ])
    return buf.getvalue().encode("utf-8")


# --- Manifest (§14.4) -------------------------------------------------------
async def build_manifest(
    db: AsyncSession,
    plant: Plant,
    *,
    scope: str,
    scope_ref: str | None,
    export_format: str,
    filetype: str,
    options: dict,
    generated_by: str | None,
    data: bytes,
) -> dict:
    spec = await get_current_specification(db, plant.id)
    scan_count = await db.scalar(
        select(func.count(ModuleScan.id)).where(
            ModuleScan.plant_id == plant.id, ModuleScan.deleted_at.is_(None)
        )
    )
    open_anomalies = await db.scalar(
        select(func.count(Anomaly.id)).where(
            Anomaly.plant_id == plant.id, Anomaly.status == AnomalyStatus.open
        )
    )
    return {
        "plant_id": str(plant.id),
        "plant_name": plant.name,
        "plant_code": plant.code,
        "specification_version": spec.version if spec else None,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "generated_by": generated_by,
        "scope": scope,
        "scope_ref": scope_ref,
        "format": export_format,
        "filetype": filetype,
        "options": options,
        "scan_count": scan_count or 0,
        "open_anomaly_count": open_anomalies or 0,
        "sha256": sha256_hex(data),
    }

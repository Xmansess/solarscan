"""Import block/flat exports back into scan records (PRD §14.5 round-trip).

Reconstructs the core fields (inverter, string, tracker, position, serial). Import
does not run validation — it rebuilds facts — so a block export -> import -> re-export
is byte-identical for the default options.
"""
from __future__ import annotations

import csv
import io
from collections import OrderedDict
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Inverter, ModuleScan, Plant, Position, PvString
from app.models.enums import EntryMethod, ScanStatus

# Each entry: (inverter_code, string_code, tracker_code|None, position_index, serial|None)
Entry = tuple[str, str, str | None, int, str | None]


def parse_block(data: bytes) -> list[Entry]:
    text = data.decode("utf-8-sig")
    entries: list[Entry] = []
    cur_inv: str | None = None
    cur_str: str | None = None
    cur_tracker: str | None = None
    for raw in text.splitlines():
        if raw == "":
            continue
        col_a, _, col_b = raw.partition(",")
        if col_b == "PV ModuleSN":
            continue
        if "/" in col_a:  # block header row
            inv, _, strc = col_a.partition("/")
            cur_inv, cur_str = inv.strip(), strc.strip()
            cur_tracker = col_b.strip() or None
        elif col_a.strip().isdigit():  # data row
            entries.append(
                (cur_inv, cur_str, cur_tracker, int(col_a.strip()), col_b.strip() or None)
            )
    return entries


def parse_flat(data: bytes) -> list[Entry]:
    text = data.decode("utf-8-sig")
    reader = csv.reader(io.StringIO(text))
    rows = list(reader)
    if not rows:
        return []
    header = {name: i for i, name in enumerate(rows[0])}

    def col(row: list[str], name: str) -> str:
        i = header.get(name)
        return row[i].strip() if i is not None and i < len(row) else ""

    entries: list[Entry] = []
    for row in rows[1:]:
        if not row:
            continue
        serial = col(row, "Serial Number")
        inv, strc, pos = col(row, "Inverter"), col(row, "String"), col(row, "Position")
        if not (serial and inv and strc and pos.isdigit()):
            continue
        entries.append((inv, strc, col(row, "Tracker") or None, int(pos), serial))
    return entries


async def _get_or_create_inverter(db, plant_id, code, cache) -> Inverter:
    if code in cache:
        return cache[code]
    inv = await db.scalar(
        select(Inverter).where(Inverter.plant_id == plant_id, Inverter.code == code)
    )
    if inv is None:
        inv = Inverter(plant_id=plant_id, code=code, expected_string_count=0)
        db.add(inv)
        await db.flush()
    cache[code] = inv
    return inv


async def apply_import(db: AsyncSession, plant: Plant, entries: list[Entry]) -> dict:
    # Group by (inverter, string) preserving first-seen order for walk_order_index.
    groups: OrderedDict = OrderedDict()
    for inv_code, str_code, tracker, idx, serial in entries:
        group = groups.setdefault(
            (inv_code, str_code), {"tracker": tracker, "max": 0, "rows": []}
        )
        if tracker and not group["tracker"]:
            group["tracker"] = tracker
        group["max"] = max(group["max"], idx)
        group["rows"].append((idx, serial))

    base_walk = await db.scalar(
        select(func.count(PvString.id))
        .join(Inverter, PvString.inverter_id == Inverter.id)
        .where(Inverter.plant_id == plant.id)
    ) or 0

    inv_cache: dict = {}
    created_strings = 0
    created_scans = 0
    walk = base_walk

    for (inv_code, str_code), group in groups.items():
        inverter = await _get_or_create_inverter(db, plant.id, inv_code, inv_cache)
        pv = await db.scalar(
            select(PvString).where(
                PvString.inverter_id == inverter.id, PvString.code == str_code
            )
        )
        if pv is None:
            pv = PvString(
                inverter_id=inverter.id,
                code=str_code,
                tracker_code=group["tracker"],
                expected_panel_count=group["max"],
                walk_order_index=walk,
            )
            db.add(pv)
            await db.flush()
            created_strings += 1
            walk += 1
        else:
            if group["max"] > pv.expected_panel_count:
                pv.expected_panel_count = group["max"]
            if group["tracker"] and not pv.tracker_code:
                pv.tracker_code = group["tracker"]

        for idx, serial in group["rows"]:
            pos = await db.scalar(
                select(Position).where(
                    Position.string_id == pv.id, Position.position_index == idx
                )
            )
            if pos is None:
                pos = Position(string_id=pv.id, position_index=idx)
                db.add(pos)
                await db.flush()
            if serial:
                occupied = await db.scalar(
                    select(ModuleScan).where(
                        ModuleScan.position_id == pos.id,
                        ModuleScan.deleted_at.is_(None),
                    )
                )
                if occupied is None:
                    db.add(
                        ModuleScan(
                            plant_id=plant.id,
                            position_id=pos.id,
                            serial=serial,
                            status=ScanStatus.installed,
                            scanned_at=datetime.now(timezone.utc),
                            entry_method=EntryMethod.manual,
                        )
                    )
                    created_scans += 1

    return {"strings_created": created_strings, "scans_created": created_scans}

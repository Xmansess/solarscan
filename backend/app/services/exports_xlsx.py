"""Styled XLSX rendering (PRD §14.1 / §14.2). Built from the CSV bytes so the XLSX
and CSV always carry identical content."""
from __future__ import annotations

import csv
import io

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

_HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
_SUBHEADER_FILL = PatternFill("solid", fgColor="DEEAF6")
_STRIPE_FILL = PatternFill("solid", fgColor="F2F2F2")
_WHITE_BOLD = Font(bold=True, color="FFFFFF")
_BOLD = Font(bold=True)


def _read_rows(csv_bytes: bytes) -> list[list[str]]:
    return list(csv.reader(io.StringIO(csv_bytes.decode("utf-8"))))


def _block_sheet(ws, rows: list[list[str]]) -> None:
    ws.title = "PV SN"
    for r_idx, row in enumerate(rows, start=1):
        col_a = row[0] if row else ""
        col_b = row[1] if len(row) > 1 else ""
        a_value: object = int(col_a) if col_a.isdigit() else col_a
        ws.cell(row=r_idx, column=1, value=a_value)
        ws.cell(row=r_idx, column=2, value=col_b)
        if "/" in col_a:  # block header
            for c in (1, 2):
                cell = ws.cell(row=r_idx, column=c)
                cell.font = _WHITE_BOLD
                cell.fill = _HEADER_FILL
        elif col_b == "PV ModuleSN":  # sub-header
            for c in (1, 2):
                cell = ws.cell(row=r_idx, column=c)
                cell.font = _BOLD
                cell.fill = _SUBHEADER_FILL
    ws.column_dimensions["A"].width = 12
    ws.column_dimensions["B"].width = 22


def _flat_sheet(ws, rows: list[list[str]], striped: bool) -> None:
    ws.title = "Panels"
    for row in rows:
        ws.append(row)
    if not rows:
        return
    width = len(rows[0])
    for c in range(1, width + 1):
        cell = ws.cell(row=1, column=c)
        cell.font = _WHITE_BOLD
        cell.fill = _HEADER_FILL
        ws.column_dimensions[get_column_letter(c)].width = 16
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(width)}{len(rows)}"
    if striped:
        for r_idx in range(2, len(rows) + 1):
            if r_idx % 2 == 0:
                for c in range(1, width + 1):
                    ws.cell(row=r_idx, column=c).fill = _STRIPE_FILL


def csv_export_to_xlsx(*, export_format: str, csv_bytes: bytes, striped: bool = True) -> bytes:
    rows = _read_rows(csv_bytes)
    wb = Workbook()
    ws = wb.active
    if export_format == "block":
        _block_sheet(ws, rows)
    else:
        _flat_sheet(ws, rows, striped)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()

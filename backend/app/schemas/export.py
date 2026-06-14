from __future__ import annotations

import enum


class ExportFormat(str, enum.Enum):
    block = "block"
    flat = "flat"


class FileType(str, enum.Enum):
    csv = "csv"
    xlsx = "xlsx"


class ExportScope(str, enum.Enum):
    plant = "plant"
    inverter = "inverter"
    section = "section"


class ColumnStyle(str, enum.Enum):
    full = "full"  # INV1
    numeric = "numeric"  # 1

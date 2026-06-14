"""Plant naming-convention defaults (§5.3) and rendering helpers."""
from __future__ import annotations

DEFAULT_NAMING_CONVENTION: dict[str, str] = {
    "inverter_format": "INV{n}",
    "string_format": "STR{n}",
    "string_full_format": "{inverter}/{string}",
    "tracker_format": "T{n}",
    "position_full_format": "{inverter}/{string}/{tracker}/{position}",
}


def merge_naming_convention(provided: dict | None) -> dict:
    """Overlay caller-provided keys on top of the defaults (ignoring None values)."""
    merged = dict(DEFAULT_NAMING_CONVENTION)
    if provided:
        merged.update({k: v for k, v in provided.items() if v is not None})
    return merged

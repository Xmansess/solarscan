"""Domain enumerations (string-valued)."""
from __future__ import annotations

import enum


class ScanStatus(str, enum.Enum):
    installed = "installed"
    swapped = "swapped"
    returned = "returned"
    hold = "hold"
    damaged_on_arrival = "damaged_on_arrival"


class EntryMethod(str, enum.Enum):
    bluetooth = "bluetooth"
    camera = "camera"
    ocr = "ocr"
    manual = "manual"


class AnomalyType(str, enum.Enum):
    duplicate_serial = "duplicate_serial"
    invalid_format = "invalid_format"
    wrong_manufacturer = "wrong_manufacturer"
    wrong_model = "wrong_model"
    position_occupied = "position_occupied"
    out_of_sequence = "out_of_sequence"
    string_count_mismatch = "string_count_mismatch"
    missing_position = "missing_position"
    empty_string = "empty_string"
    inverter_undercount = "inverter_undercount"
    unscanned_tracker = "unscanned_tracker"
    manifest_orphan = "manifest_orphan"
    manifest_missing = "manifest_missing"
    batch_mismatch = "batch_mismatch"


class Severity(str, enum.Enum):
    info = "info"
    warning = "warning"
    error = "error"


class AnomalyStatus(str, enum.Enum):
    open = "open"
    resolved = "resolved"
    accepted = "accepted"  # explicitly overridden with a logged note (gates sign-off OK)


class UserRole(str, enum.Enum):
    admin = "admin"
    site_lead = "site_lead"
    technician = "technician"
    viewer = "viewer"


class SignOffScope(str, enum.Enum):
    section = "section"
    inverter = "inverter"
    plant = "plant"

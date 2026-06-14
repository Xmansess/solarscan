"""SQLAlchemy models. Importing this package registers the full domain schema."""
from __future__ import annotations

from app.models.anomaly import Anomaly
from app.models.base import Base
from app.models.enums import (
    AnomalyStatus,
    AnomalyType,
    EntryMethod,
    ScanStatus,
    Severity,
    SignOffScope,
    UserRole,
)
from app.models.exception_ import ScanException
from app.models.inverter import Inverter
from app.models.manifest import ShipmentManifest
from app.models.plant import Plant
from app.models.position import Position
from app.models.pvstring import PvString
from app.models.scan import ModuleScan
from app.models.signoff import SignOff
from app.models.specification import PlantSpecification
from app.models.user import User

__all__ = [
    "Base",
    "Plant",
    "PlantSpecification",
    "Inverter",
    "PvString",
    "Position",
    "ModuleScan",
    "Anomaly",
    "ShipmentManifest",
    "ScanException",
    "SignOff",
    "User",
    "AnomalyType",
    "AnomalyStatus",
    "Severity",
    "ScanStatus",
    "EntryMethod",
    "SignOffScope",
    "UserRole",
]

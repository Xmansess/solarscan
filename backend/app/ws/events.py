"""Helpers for publishing supervisor live-feed events (PRD §9.6)."""
from __future__ import annotations

import uuid

from app.ws.manager import manager


async def publish(plant_id: uuid.UUID | str, event: str, data: dict) -> None:
    await manager.broadcast(str(plant_id), {"event": event, "data": data})

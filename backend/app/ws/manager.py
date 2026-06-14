"""In-process per-plant WebSocket connection manager for the supervisor live feed."""
from __future__ import annotations

from collections import defaultdict

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self._plants: dict[str, set[WebSocket]] = defaultdict(set)

    async def connect(self, plant_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._plants[plant_id].add(websocket)

    def disconnect(self, plant_id: str, websocket: WebSocket) -> None:
        self._plants[plant_id].discard(websocket)

    async def broadcast(self, plant_id: str, message: dict) -> None:
        dead: list[WebSocket] = []
        for websocket in list(self._plants.get(plant_id, ())):
            try:
                await websocket.send_json(message)
            except Exception:
                dead.append(websocket)
        for websocket in dead:
            self.disconnect(plant_id, websocket)

    def count(self, plant_id: str) -> int:
        return len(self._plants.get(plant_id, ()))


manager = ConnectionManager()

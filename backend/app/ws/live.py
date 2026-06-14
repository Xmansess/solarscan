"""Supervisor live-feed WebSocket endpoint: WS /api/plants/{plant_id}/live.

Server pushes events: scan, anomaly, signoff, progress (PRD §9.6). For v1 the socket
is unauthenticated in stub mode; production should pass and validate a bearer token via
a query parameter.
"""
from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.ws.manager import manager

router = APIRouter()


@router.websocket("/api/plants/{plant_id}/live")
async def live(websocket: WebSocket, plant_id: str) -> None:
    await manager.connect(plant_id, websocket)
    try:
        while True:
            # We don't expect client messages; this keeps the socket open.
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(plant_id, websocket)

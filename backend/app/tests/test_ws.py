from __future__ import annotations

from app.ws.manager import ConnectionManager


class _FakeWS:
    def __init__(self) -> None:
        self.sent: list[dict] = []
        self.accepted = False

    async def accept(self) -> None:
        self.accepted = True

    async def send_json(self, message: dict) -> None:
        self.sent.append(message)


async def test_manager_broadcast_and_disconnect():
    manager = ConnectionManager()
    ws = _FakeWS()
    await manager.connect("plant-1", ws)
    assert ws.accepted is True
    assert manager.count("plant-1") == 1

    await manager.broadcast("plant-1", {"event": "scan", "data": {"x": 1}})
    await manager.broadcast("plant-2", {"event": "noop"})  # no subscribers
    assert ws.sent == [{"event": "scan", "data": {"x": 1}}]

    manager.disconnect("plant-1", ws)
    assert manager.count("plant-1") == 0


async def test_manager_drops_dead_sockets():
    manager = ConnectionManager()

    class _DeadWS(_FakeWS):
        async def send_json(self, message: dict) -> None:
            raise RuntimeError("socket closed")

    ws = _DeadWS()
    await manager.connect("p", ws)
    await manager.broadcast("p", {"event": "x"})  # must not raise
    assert manager.count("p") == 0

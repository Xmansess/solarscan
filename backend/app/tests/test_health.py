from __future__ import annotations


async def test_health_ok(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert "version" in body


async def test_openapi_served(client):
    resp = await client.get("/api/openapi.json")
    assert resp.status_code == 200
    spec = resp.json()
    assert spec["info"]["title"] == "SolarScan API"
    # A representative sample of the M1 surface is documented.
    assert "/api/plants" in spec["paths"]
    assert "/api/plants/{plant_id}/specification" in spec["paths"]

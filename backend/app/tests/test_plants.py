from __future__ import annotations

import uuid


async def test_create_plant_as_admin(client, auth_headers):
    headers = await auth_headers("admin")
    resp = await client.post(
        "/api/plants",
        headers=headers,
        json={
            "name": "Ventus 2",
            "code": "ventus2",
            "timezone": "Asia/Yerevan",
            "latitude": 40.123456,
            "longitude": 44.567890,
        },
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["code"] == "ventus2"
    assert body["latitude"] == 40.123456
    assert body["longitude"] == 44.567890
    # Default naming convention is applied.
    assert body["naming_convention"]["string_full_format"] == "{inverter}/{string}"


async def test_create_plant_requires_admin(client, auth_headers):
    headers = await auth_headers("technician")
    resp = await client.post(
        "/api/plants", headers=headers, json={"name": "X", "code": "x1"}
    )
    assert resp.status_code == 403


async def test_create_plant_unauthenticated(client):
    resp = await client.post("/api/plants", json={"name": "X", "code": "x1"})
    assert resp.status_code == 401


async def test_duplicate_code_conflict(client, auth_headers):
    headers = await auth_headers("admin")
    payload = {"name": "Dup", "code": "dup"}
    first = await client.post("/api/plants", headers=headers, json=payload)
    assert first.status_code == 201
    second = await client.post("/api/plants", headers=headers, json=payload)
    assert second.status_code == 409


async def test_list_and_get_plant(client, auth_headers):
    headers = await auth_headers("admin")
    created = await client.post(
        "/api/plants", headers=headers, json={"name": "P1", "code": "p1"}
    )
    plant_id = created.json()["id"]

    listing = await client.get("/api/plants", headers=headers)
    assert listing.status_code == 200
    assert any(p["id"] == plant_id for p in listing.json())

    got = await client.get(f"/api/plants/{plant_id}", headers=headers)
    assert got.status_code == 200
    assert got.json()["code"] == "p1"


async def test_get_missing_plant_404(client, auth_headers):
    headers = await auth_headers("viewer")
    resp = await client.get(f"/api/plants/{uuid.uuid4()}", headers=headers)
    assert resp.status_code == 404


async def test_patch_plant(client, auth_headers):
    admin = await auth_headers("admin")
    created = await client.post(
        "/api/plants", headers=admin, json={"name": "Old", "code": "patchme"}
    )
    plant_id = created.json()["id"]

    lead = await auth_headers("site_lead")
    patched = await client.patch(
        f"/api/plants/{plant_id}",
        headers=lead,
        json={"name": "New Name", "latitude": 10.0, "longitude": 20.0},
    )
    assert patched.status_code == 200
    body = patched.json()
    assert body["name"] == "New Name"
    assert body["latitude"] == 10.0
    assert body["longitude"] == 20.0


async def test_patch_plant_forbidden_for_technician(client, auth_headers):
    admin = await auth_headers("admin")
    created = await client.post(
        "/api/plants", headers=admin, json={"name": "Old", "code": "noedit"}
    )
    plant_id = created.json()["id"]
    tech = await auth_headers("technician")
    resp = await client.patch(
        f"/api/plants/{plant_id}", headers=tech, json={"name": "Nope"}
    )
    assert resp.status_code == 403

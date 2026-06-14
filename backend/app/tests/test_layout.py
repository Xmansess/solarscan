from __future__ import annotations

import uuid

import pytest_asyncio


@pytest_asyncio.fixture
async def plant_id(client, auth_headers) -> str:
    headers = await auth_headers("admin")
    resp = await client.post(
        "/api/plants", headers=headers, json={"name": "Layout", "code": "layout"}
    )
    return resp.json()["id"]


async def _create_inverter(client, headers, plant_id, code="INV1") -> str:
    resp = await client.post(
        f"/api/plants/{plant_id}/inverters",
        headers=headers,
        json={"code": code, "expected_string_count": 4},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


async def _create_string(client, headers, plant_id, inverter_id, code="STR1") -> str:
    resp = await client.post(
        f"/api/plants/{plant_id}/strings",
        headers=headers,
        json={
            "inverter_id": inverter_id,
            "code": code,
            "tracker_code": "T86",
            "expected_panel_count": 26,
            "walk_order_index": 1,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


async def test_inverter_crud(client, auth_headers, plant_id):
    headers = await auth_headers("admin")
    inv_id = await _create_inverter(client, headers, plant_id)

    listing = await client.get(f"/api/plants/{plant_id}/inverters", headers=headers)
    assert listing.status_code == 200
    assert len(listing.json()) == 1

    # Duplicate code -> 409
    dup = await client.post(
        f"/api/plants/{plant_id}/inverters",
        headers=headers,
        json={"code": "INV1"},
    )
    assert dup.status_code == 409

    patched = await client.patch(
        f"/api/plants/{plant_id}/inverters/{inv_id}",
        headers=headers,
        json={"expected_string_count": 8},
    )
    assert patched.json()["expected_string_count"] == 8

    deleted = await client.delete(
        f"/api/plants/{plant_id}/inverters/{inv_id}", headers=headers
    )
    assert deleted.status_code == 204


async def test_string_under_inverter(client, auth_headers, plant_id):
    headers = await auth_headers("admin")
    inv_id = await _create_inverter(client, headers, plant_id)
    str_id = await _create_string(client, headers, plant_id, inv_id)

    listing = await client.get(f"/api/plants/{plant_id}/strings", headers=headers)
    assert listing.status_code == 200
    assert listing.json()[0]["id"] == str_id
    assert listing.json()[0]["tracker_code"] == "T86"


async def test_string_rejects_inverter_from_other_plant(client, auth_headers, plant_id):
    headers = await auth_headers("admin")
    # Inverter belongs to a *different* plant.
    other = await client.post(
        "/api/plants", headers=headers, json={"name": "Other", "code": "other"}
    )
    other_inv = await _create_inverter(client, headers, other.json()["id"])

    resp = await client.post(
        f"/api/plants/{plant_id}/strings",
        headers=headers,
        json={"inverter_id": other_inv, "code": "STRX"},
    )
    assert resp.status_code == 404


async def test_generate_positions(client, auth_headers, plant_id):
    headers = await auth_headers("admin")
    inv_id = await _create_inverter(client, headers, plant_id)
    str_id = await _create_string(client, headers, plant_id, inv_id)

    gen = await client.post(
        f"/api/plants/{plant_id}/positions/generate",
        headers=headers,
        json={"string_id": str_id},
    )
    assert gen.status_code == 201
    positions = gen.json()
    assert len(positions) == 26
    assert positions[0]["position_index"] == 1
    assert positions[-1]["position_index"] == 26

    # Re-generating creates nothing new (idempotent).
    again = await client.post(
        f"/api/plants/{plant_id}/positions/generate",
        headers=headers,
        json={"string_id": str_id},
    )
    assert again.status_code == 201
    assert again.json() == []

    # Listing, filtered by string.
    listing = await client.get(
        f"/api/plants/{plant_id}/positions",
        headers=headers,
        params={"string_id": str_id},
    )
    assert len(listing.json()) == 26


async def test_position_crud_and_ownership(client, auth_headers, plant_id):
    headers = await auth_headers("admin")
    inv_id = await _create_inverter(client, headers, plant_id)
    str_id = await _create_string(client, headers, plant_id, inv_id)

    created = await client.post(
        f"/api/plants/{plant_id}/positions",
        headers=headers,
        json={
            "string_id": str_id,
            "position_index": 1,
            "expected_manufacturer": "Jinko",
        },
    )
    assert created.status_code == 201
    pos_id = created.json()["id"]

    # Duplicate position index on same string -> 409
    dup = await client.post(
        f"/api/plants/{plant_id}/positions",
        headers=headers,
        json={"string_id": str_id, "position_index": 1},
    )
    assert dup.status_code == 409

    patched = await client.patch(
        f"/api/plants/{plant_id}/positions/{pos_id}",
        headers=headers,
        json={"expected_model": "Tiger Neo 605W"},
    )
    assert patched.json()["expected_model"] == "Tiger Neo 605W"

    # A position id from a different plant context -> 404
    missing = await client.get(
        f"/api/plants/{plant_id}/positions/{uuid.uuid4()}", headers=headers
    )
    assert missing.status_code == 404

    deleted = await client.delete(
        f"/api/plants/{plant_id}/positions/{pos_id}", headers=headers
    )
    assert deleted.status_code == 204


async def test_string_get_patch_delete(client, auth_headers, plant_id):
    headers = await auth_headers("admin")
    inv_id = await _create_inverter(client, headers, plant_id)
    str_id = await _create_string(client, headers, plant_id, inv_id)

    got = await client.get(f"/api/plants/{plant_id}/strings/{str_id}", headers=headers)
    assert got.status_code == 200
    assert got.json()["code"] == "STR1"

    patched = await client.patch(
        f"/api/plants/{plant_id}/strings/{str_id}",
        headers=headers,
        json={"expected_panel_count": 30, "walk_order_index": 5},
    )
    assert patched.status_code == 200
    assert patched.json()["expected_panel_count"] == 30
    assert patched.json()["walk_order_index"] == 5

    deleted = await client.delete(
        f"/api/plants/{plant_id}/strings/{str_id}", headers=headers
    )
    assert deleted.status_code == 204

    missing = await client.get(
        f"/api/plants/{plant_id}/strings/{str_id}", headers=headers
    )
    assert missing.status_code == 404


async def test_layout_create_requires_admin(client, auth_headers, plant_id):
    tech = await auth_headers("technician")
    resp = await client.post(
        f"/api/plants/{plant_id}/inverters", headers=tech, json={"code": "INVX"}
    )
    assert resp.status_code == 403

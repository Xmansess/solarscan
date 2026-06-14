from __future__ import annotations

import uuid

VALID_SPEC = {
    "expected_panels_per_string": 26,
    "expected_strings_per_inverter": 10,
    "expected_inverters": 5,
    "panel_manufacturers": [
        {
            "manufacturer": "Jinko",
            "model": "Tiger Neo 605W",
            "allowed_sn_regex": r"^4623\d{2}I\d{7}$",
        }
    ],
    "tracker_to_strings_map": {"T86": ["INV1/STR1", "INV1/STR2"]},
}


async def _make_plant(client, headers, code="spec-plant") -> str:
    resp = await client.post(
        "/api/plants", headers=headers, json={"name": "Spec Plant", "code": code}
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


async def test_create_specification_computes_total(client, auth_headers):
    headers = await auth_headers("admin")
    plant_id = await _make_plant(client, headers)

    resp = await client.post(
        f"/api/plants/{plant_id}/specification", headers=headers, json=VALID_SPEC
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["version"] == 1
    # 26 * 10 * 5
    assert body["expected_total_panels"] == 1300


async def test_specification_versions_increment(client, auth_headers):
    headers = await auth_headers("admin")
    plant_id = await _make_plant(client, headers, code="spec-versions")

    first = await client.post(
        f"/api/plants/{plant_id}/specification", headers=headers, json=VALID_SPEC
    )
    second = await client.post(
        f"/api/plants/{plant_id}/specification", headers=headers, json=VALID_SPEC
    )
    assert first.json()["version"] == 1
    assert second.json()["version"] == 2

    current = await client.get(
        f"/api/plants/{plant_id}/specification", headers=headers
    )
    assert current.status_code == 200
    assert current.json()["version"] == 2

    history = await client.get(
        f"/api/plants/{plant_id}/specifications", headers=headers
    )
    assert [s["version"] for s in history.json()] == [2, 1]


async def test_current_specification_404_when_none(client, auth_headers):
    headers = await auth_headers("admin")
    plant_id = await _make_plant(client, headers, code="no-spec")
    resp = await client.get(f"/api/plants/{plant_id}/specification", headers=headers)
    assert resp.status_code == 404


async def test_specification_requires_admin(client, auth_headers):
    admin = await auth_headers("admin")
    plant_id = await _make_plant(client, admin, code="spec-perm")
    tech = await auth_headers("technician")
    resp = await client.post(
        f"/api/plants/{plant_id}/specification", headers=tech, json=VALID_SPEC
    )
    assert resp.status_code == 403


async def test_specification_invalid_regex_rejected(client, auth_headers):
    headers = await auth_headers("admin")
    plant_id = await _make_plant(client, headers, code="bad-regex")
    bad = {**VALID_SPEC, "panel_manufacturers": [
        {"manufacturer": "X", "model": "Y", "allowed_sn_regex": "([unclosed"}
    ]}
    resp = await client.post(
        f"/api/plants/{plant_id}/specification", headers=headers, json=bad
    )
    assert resp.status_code == 422


async def test_specification_panels_per_string_bounds(client, auth_headers):
    headers = await auth_headers("admin")
    plant_id = await _make_plant(client, headers, code="bad-bounds")
    bad = {**VALID_SPEC, "expected_panels_per_string": 5}  # below the min of 10
    resp = await client.post(
        f"/api/plants/{plant_id}/specification", headers=headers, json=bad
    )
    assert resp.status_code == 422


async def test_specification_requires_one_manufacturer(client, auth_headers):
    headers = await auth_headers("admin")
    plant_id = await _make_plant(client, headers, code="no-mfr")
    bad = {**VALID_SPEC, "panel_manufacturers": []}
    resp = await client.post(
        f"/api/plants/{plant_id}/specification", headers=headers, json=bad
    )
    assert resp.status_code == 422


async def test_specification_on_missing_plant_404(client, auth_headers):
    headers = await auth_headers("admin")
    resp = await client.post(
        f"/api/plants/{uuid.uuid4()}/specification", headers=headers, json=VALID_SPEC
    )
    assert resp.status_code == 404

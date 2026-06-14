from __future__ import annotations


async def test_manifest_create_and_list(client, configured_plant):
    cp = configured_plant
    created = await client.post(
        f"/api/plants/{cp['plant_id']}/manifests",
        headers=cp["headers"],
        json={
            "pallet_code": "PAL-001",
            "manufacturer": "Jinko",
            "serials": ["462310I3531664", "462310I3531665"],
        },
    )
    assert created.status_code == 201
    assert created.json()["serials"] == ["462310I3531664", "462310I3531665"]

    listing = await client.get(
        f"/api/plants/{cp['plant_id']}/manifests", headers=cp["headers"]
    )
    assert len(listing.json()) == 1


async def test_manifest_forbidden_for_technician(client, configured_plant, auth_headers):
    tech = await auth_headers("technician")
    resp = await client.post(
        f"/api/plants/{configured_plant['plant_id']}/manifests",
        headers=tech,
        json={"serials": ["x"]},
    )
    assert resp.status_code == 403


async def test_exception_create_and_resolve(client, configured_plant, auth_headers):
    cp = configured_plant
    tech = await auth_headers("technician")
    created = await client.post(
        f"/api/plants/{cp['plant_id']}/exceptions",
        headers=tech,
        json={"reason_code": "damaged", "comment": "cracked glass on arrival"},
    )
    assert created.status_code == 201
    exc_id = created.json()["id"]
    assert created.json()["resolved"] is False

    patched = await client.patch(
        f"/api/plants/{cp['plant_id']}/exceptions/{exc_id}",
        headers=tech,
        json={"resolved": True},
    )
    assert patched.json()["resolved"] is True

    listing = await client.get(
        f"/api/plants/{cp['plant_id']}/exceptions", headers=cp["headers"]
    )
    assert len(listing.json()) == 1


async def test_anomaly_list_filter_and_resolve(client, configured_plant, auth_headers):
    cp = configured_plant
    # Produce an error-severity anomaly via an invalid-format scan.
    await client.post(
        f"/api/plants/{cp['plant_id']}/scans",
        headers=cp["headers"],
        json={"position_ref": {"inverter": "INV1", "string": "STR1", "position": 1}, "serial": "BADSERIAL"},
    )
    open_errors = await client.get(
        f"/api/plants/{cp['plant_id']}/anomalies",
        headers=cp["headers"],
        params={"status": "open", "severity": "error"},
    )
    assert open_errors.status_code == 200
    anomalies = open_errors.json()
    assert any(a["type"] == "invalid_format" for a in anomalies)
    anomaly_id = anomalies[0]["id"]

    lead = await auth_headers("site_lead")
    resolved = await client.patch(
        f"/api/plants/{cp['plant_id']}/anomalies/{anomaly_id}",
        headers=lead,
        json={"status": "resolved", "resolution_note": "re-scanned with correct gun"},
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"
    assert resolved.json()["resolved_by"] is not None

    still_open = await client.get(
        f"/api/plants/{cp['plant_id']}/anomalies",
        headers=cp["headers"],
        params={"status": "open"},
    )
    assert all(a["id"] != anomaly_id for a in still_open.json())


async def test_anomaly_resolve_requires_lead(client, configured_plant, auth_headers):
    cp = configured_plant
    await client.post(
        f"/api/plants/{cp['plant_id']}/scans",
        headers=cp["headers"],
        json={"position_ref": {"inverter": "INV1", "string": "STR1", "position": 1}, "serial": "BADSERIAL"},
    )
    anomalies = (
        await client.get(
            f"/api/plants/{cp['plant_id']}/anomalies", headers=cp["headers"]
        )
    ).json()
    tech = await auth_headers("technician")
    resp = await client.patch(
        f"/api/plants/{cp['plant_id']}/anomalies/{anomalies[0]['id']}",
        headers=tech,
        json={"status": "resolved"},
    )
    assert resp.status_code == 403

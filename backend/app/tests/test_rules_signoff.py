from __future__ import annotations

import pytest_asyncio

# Five valid Jinko serials (match ^4623\d{2}I\d{7}$), shared prefix to avoid batch noise.
SERIALS = [f"462310I353100{i}" for i in range(1, 6)]


async def _scan(client, pid, headers, serial, pos):
    return await client.post(
        f"/api/plants/{pid}/scans",
        headers=headers,
        json={"position_ref": {"inverter": "INV1", "string": "STR1", "position": pos}, "serial": serial},
    )


@pytest_asyncio.fixture
async def rules_plant(client, auth_headers):
    """Plant with one inverter (expects 1 string) and a 5-panel string, no scans yet."""
    headers = await auth_headers("admin")
    pid = (
        await client.post(
            "/api/plants", headers=headers, json={"name": "Rules Plant", "code": "rules"}
        )
    ).json()["id"]
    await client.post(
        f"/api/plants/{pid}/specification",
        headers=headers,
        json={
            "expected_panels_per_string": 26, "expected_strings_per_inverter": 1,
            "expected_inverters": 1,
            "panel_manufacturers": [
                {"manufacturer": "Jinko", "model": "Tiger Neo 605W", "allowed_sn_regex": r"^4623\d{2}I\d{7}$"}
            ],
        },
    )
    inv = (
        await client.post(
            f"/api/plants/{pid}/inverters", headers=headers,
            json={"code": "INV1", "expected_string_count": 1},
        )
    ).json()
    pv = (
        await client.post(
            f"/api/plants/{pid}/strings", headers=headers,
            json={"inverter_id": inv["id"], "code": "STR1", "tracker_code": "T86",
                  "expected_panel_count": 5, "walk_order_index": 1},
        )
    ).json()
    await client.post(
        f"/api/plants/{pid}/positions/generate", headers=headers, json={"string_id": pv["id"]}
    )
    return {"plant_id": pid, "headers": headers}


async def _recompute(client, cp):
    return await client.post(
        f"/api/plants/{cp['plant_id']}/anomalies/recompute", headers=cp["headers"]
    )


async def test_recompute_partial_plant_flags_errors(client, rules_plant):
    cp = rules_plant
    await _scan(client, cp["plant_id"], cp["headers"], SERIALS[0], 1)
    await _scan(client, cp["plant_id"], cp["headers"], SERIALS[1], 2)

    result = (await _recompute(client, cp)).json()
    by_type = result["by_type"]
    assert by_type.get("missing_position") == 3  # positions 3, 4, 5
    assert "string_count_mismatch" in by_type  # E-01 and P-01
    assert "inverter_undercount" in by_type  # P-03


async def test_signoff_blocked_by_open_errors(client, rules_plant):
    cp = rules_plant
    await _scan(client, cp["plant_id"], cp["headers"], SERIALS[0], 1)
    await _recompute(client, cp)
    resp = await client.post(
        f"/api/plants/{cp['plant_id']}/signoff", headers=cp["headers"], json={"scope": "plant"}
    )
    assert resp.status_code == 409


async def test_signoff_succeeds_when_complete(client, rules_plant):
    cp = rules_plant
    for i, serial in enumerate(SERIALS, start=1):
        await _scan(client, cp["plant_id"], cp["headers"], serial, i)
    result = (await _recompute(client, cp)).json()
    assert result["created"] == 0  # fully and correctly scanned

    resp = await client.post(
        f"/api/plants/{cp['plant_id']}/signoff", headers=cp["headers"], json={"scope": "plant"}
    )
    assert resp.status_code == 201, resp.text
    assert len(resp.json()["attestation_hash"]) == 64


async def test_signoff_after_accepting_anomalies(client, rules_plant, auth_headers):
    cp = rules_plant
    await _scan(client, cp["plant_id"], cp["headers"], SERIALS[0], 1)
    await _recompute(client, cp)

    lead = await auth_headers("site_lead")
    open_errors = (
        await client.get(
            f"/api/plants/{cp['plant_id']}/anomalies",
            headers=cp["headers"],
            params={"status": "open", "severity": "error", "limit": 1000},
        )
    ).json()
    for anomaly in open_errors:
        await client.patch(
            f"/api/plants/{cp['plant_id']}/anomalies/{anomaly['id']}",
            headers=lead,
            json={"status": "accepted", "resolution_note": "partial section, accepted by lead"},
        )

    resp = await client.post(
        f"/api/plants/{cp['plant_id']}/signoff", headers=lead, json={"scope": "plant"}
    )
    assert resp.status_code == 201


async def test_recompute_idempotent(client, rules_plant):
    cp = rules_plant
    await _scan(client, cp["plant_id"], cp["headers"], SERIALS[0], 1)
    await _recompute(client, cp)
    first = (
        await client.get(
            f"/api/plants/{cp['plant_id']}/anomalies",
            headers=cp["headers"], params={"status": "open", "limit": 1000},
        )
    ).json()
    await _recompute(client, cp)
    second = (
        await client.get(
            f"/api/plants/{cp['plant_id']}/anomalies",
            headers=cp["headers"], params={"status": "open", "limit": 1000},
        )
    ).json()
    assert len(first) == len(second)


async def test_manifest_reconciliation(client, rules_plant):
    cp = rules_plant
    await _scan(client, cp["plant_id"], cp["headers"], SERIALS[0], 1)  # scanned, on no manifest
    await client.post(
        f"/api/plants/{cp['plant_id']}/manifests",
        headers=cp["headers"],
        json={"serials": ["462399I9999999"]},  # on manifest, never scanned
    )
    by_type = (await _recompute(client, cp)).json()["by_type"]
    assert by_type.get("manifest_orphan") == 1  # P-04: manifest serial not installed
    assert by_type.get("manifest_missing") == 1  # P-05: installed serial not on manifest


async def test_stats(client, rules_plant):
    cp = rules_plant
    await _scan(client, cp["plant_id"], cp["headers"], SERIALS[0], 1)
    await _scan(client, cp["plant_id"], cp["headers"], SERIALS[1], 2)
    stats = (await client.get(f"/api/plants/{cp['plant_id']}/stats", headers=cp["headers"])).json()
    assert stats["scanned"] == 2
    assert stats["expected"] == 5

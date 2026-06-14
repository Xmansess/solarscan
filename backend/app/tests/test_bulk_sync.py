from __future__ import annotations

import uuid


async def _bulk(client, cp, scans):
    return await client.post(
        f"/api/plants/{cp['plant_id']}/scans/bulk",
        headers=cp["headers"],
        json={"scans": scans},
    )


async def test_bulk_idempotent_by_client_id(client, configured_plant):
    cid = str(uuid.uuid4())
    scan = {
        "client_id": cid,
        "position_ref": {"inverter": "INV1", "string": "STR1", "position": 1},
        "serial": "462310I3531664",
    }
    first = await _bulk(client, configured_plant, [scan])
    assert first.status_code == 200
    assert first.json()["accepted"] == 1

    # Re-syncing the same client_id must not create a second scan.
    second = await _bulk(client, configured_plant, [scan])
    body = second.json()
    assert body["results"][0]["idempotent"] is True
    assert body["accepted"] == 0

    listing = await client.get(
        f"/api/plants/{configured_plant['plant_id']}/scans",
        headers=configured_plant["headers"],
    )
    assert len(listing.json()) == 1


async def test_cross_device_duplicate_detected_after_sync(client, configured_plant):
    cp = configured_plant
    device_a = {
        "client_id": str(uuid.uuid4()),
        "position_ref": {"inverter": "INV1", "string": "STR1", "position": 1},
        "serial": "462310I3531664",
        "device_id": "tablet-A",
    }
    device_b = {
        "client_id": str(uuid.uuid4()),
        "position_ref": {"inverter": "INV1", "string": "STR1", "position": 2},
        "serial": "462310I3531664",  # same serial, different device, offline
        "device_id": "tablet-B",
    }
    await _bulk(client, cp, [device_a])
    result_b = (await _bulk(client, cp, [device_b])).json()["results"][0]
    assert "duplicate_serial" in {a["type"] for a in result_b["anomalies"]}


async def test_bulk_multiple_accepted(client, configured_plant):
    scans = [
        {
            "client_id": str(uuid.uuid4()),
            "position_ref": {"inverter": "INV1", "string": "STR1", "position": i},
            "serial": f"462310I353166{i}",
        }
        for i in range(1, 4)
    ]
    resp = await _bulk(client, configured_plant, scans)
    body = resp.json()
    assert body["accepted"] == 3
    assert body["anomalies_created"] == 0

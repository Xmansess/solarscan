from __future__ import annotations

VALID_SERIAL = "462310I3531664"


async def _scan(client, cp, serial, position, **extra):
    body = {
        "position_ref": {"inverter": "INV1", "string": "STR1", "position": position},
        "serial": serial,
        **extra,
    }
    return await client.post(
        f"/api/plants/{cp['plant_id']}/scans", headers=cp["headers"], json=body
    )


def _types(result_json, key="anomalies"):
    return {a["type"] for a in result_json[key]}


async def test_valid_scan_accepted(client, configured_plant):
    resp = await _scan(client, configured_plant, VALID_SERIAL, 1)
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["accepted"] is True
    assert body["blocked"] is False
    assert body["anomalies"] == []
    # Manufacturer/model were derived from the matching regex rule.
    scan = await client.get(
        f"/api/plants/{configured_plant['plant_id']}/scans/{body['scan_id']}",
        headers=configured_plant["headers"],
    )
    assert scan.json()["manufacturer"] == "Jinko"


async def test_v01_invalid_format_blocks(client, configured_plant):
    resp = await _scan(client, configured_plant, "NOT-A-VALID-SERIAL", 1)
    body = resp.json()
    assert body["blocked"] is True
    assert "invalid_format" in _types(body)


async def test_v02_duplicate_serial(client, configured_plant):
    first = await _scan(client, configured_plant, VALID_SERIAL, 1)
    assert first.json()["blocked"] is False
    second = await _scan(client, configured_plant, VALID_SERIAL, 2)
    body = second.json()
    assert body["blocked"] is True
    assert "duplicate_serial" in _types(body)


async def test_v03_wrong_manufacturer(client, configured_plant):
    cp = configured_plant
    positions = (
        await client.get(
            f"/api/plants/{cp['plant_id']}/positions",
            headers=cp["headers"],
            params={"string_id": cp["string_id"]},
        )
    ).json()
    pos1 = next(p for p in positions if p["position_index"] == 1)
    await client.patch(
        f"/api/plants/{cp['plant_id']}/positions/{pos1['id']}",
        headers=cp["headers"],
        json={"expected_manufacturer": "Trina Solar"},
    )
    resp = await _scan(client, cp, VALID_SERIAL, 1)  # resolves to Jinko
    body = resp.json()
    assert body["blocked"] is True
    assert "wrong_manufacturer" in _types(body)


async def test_v04_position_occupied(client, configured_plant):
    await _scan(client, configured_plant, "462310I3531664", 1)
    # A different valid serial at the same position -> occupied (not a duplicate).
    resp = await _scan(client, configured_plant, "462310I3531999", 1)
    body = resp.json()
    assert "position_occupied" in _types(body)
    assert body["blocked"] is True


async def test_v05_out_of_sequence_warns(client, configured_plant):
    resp = await _scan(client, configured_plant, VALID_SERIAL, 3)  # string empty -> expected 1
    body = resp.json()
    assert "out_of_sequence" in _types(body)
    assert body["blocked"] is False  # warning only


async def test_v06_manifest_missing_warning(client, configured_plant):
    cp = configured_plant
    await client.post(
        f"/api/plants/{cp['plant_id']}/manifests",
        headers=cp["headers"],
        json={"pallet_code": "P1", "serials": ["462310I3531664"]},
    )
    # A valid-format serial that is NOT on the manifest.
    resp = await _scan(client, cp, "462399I3531111", 1)
    body = resp.json()
    assert body["blocked"] is False
    assert "manifest_missing" in _types(body, key="warnings")


async def test_v07_batch_mismatch_warning(client, configured_plant):
    await _scan(client, configured_plant, "462310I3531664", 1)  # prefix 462310
    resp = await _scan(client, configured_plant, "462399I3531000", 2)  # prefix 462399
    body = resp.json()
    assert "batch_mismatch" in _types(body)
    assert body["blocked"] is False


async def test_scan_requires_scanner_role(client, configured_plant, auth_headers):
    viewer = await auth_headers("viewer")
    resp = await client.post(
        f"/api/plants/{configured_plant['plant_id']}/scans",
        headers=viewer,
        json={"position_ref": {"inverter": "INV1", "string": "STR1", "position": 1}, "serial": VALID_SERIAL},
    )
    assert resp.status_code == 403


async def test_soft_delete_scan(client, configured_plant):
    cp = configured_plant
    created = await _scan(client, cp, VALID_SERIAL, 1)
    scan_id = created.json()["scan_id"]
    deleted = await client.delete(
        f"/api/plants/{cp['plant_id']}/scans/{scan_id}", headers=cp["headers"]
    )
    assert deleted.status_code == 204
    gone = await client.get(
        f"/api/plants/{cp['plant_id']}/scans/{scan_id}", headers=cp["headers"]
    )
    assert gone.status_code == 404
    # Soft-deleted serial no longer triggers a duplicate.
    again = await _scan(client, cp, VALID_SERIAL, 1)
    assert "duplicate_serial" not in _types(again.json())


async def test_list_scans_filtered(client, configured_plant):
    cp = configured_plant
    await _scan(client, cp, "462310I3531664", 1)
    await _scan(client, cp, "462310I3531665", 2)

    by_layout = await client.get(
        f"/api/plants/{cp['plant_id']}/scans",
        headers=cp["headers"],
        params={"inverter": "INV1", "string": "STR1"},
    )
    assert len(by_layout.json()) == 2

    by_serial = await client.get(
        f"/api/plants/{cp['plant_id']}/scans",
        headers=cp["headers"],
        params={"serial": "462310I3531664"},
    )
    assert len(by_serial.json()) == 1

    by_status = await client.get(
        f"/api/plants/{cp['plant_id']}/scans",
        headers=cp["headers"],
        params={"status": "installed"},
    )
    assert len(by_status.json()) == 2


async def test_patch_scan_swap_chain(client, configured_plant):
    cp = configured_plant
    original = (await _scan(client, cp, "462310I3531664", 1)).json()
    replacement = (await _scan(client, cp, "462310I3531999", 2)).json()
    patched = await client.patch(
        f"/api/plants/{cp['plant_id']}/scans/{replacement['scan_id']}",
        headers=cp["headers"],
        json={"status": "swapped", "previous_scan_id": original["scan_id"]},
    )
    assert patched.status_code == 200
    assert patched.json()["status"] == "swapped"
    assert patched.json()["previous_scan_id"] == original["scan_id"]

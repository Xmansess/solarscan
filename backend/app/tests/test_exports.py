from __future__ import annotations

import pytest_asyncio

S1, S2, S4 = "462310I3531664", "462310I3531665", "462310I3531668"


async def _scan(client, pid, headers, serial, pos):
    return await client.post(
        f"/api/plants/{pid}/scans",
        headers=headers,
        json={
            "position_ref": {"inverter": "INV1", "string": "STR1", "position": pos},
            "serial": serial,
        },
    )


@pytest_asyncio.fixture
async def export_plant(client, auth_headers):
    """Plant with a 5-panel string STR1/T86, scans at positions 1, 2, 4 (gaps at 3, 5)."""
    headers = await auth_headers("admin")
    pid = (
        await client.post(
            "/api/plants", headers=headers, json={"name": "Export Plant", "code": "exp"}
        )
    ).json()["id"]
    await client.post(
        f"/api/plants/{pid}/specification",
        headers=headers,
        json={
            "expected_panels_per_string": 26,
            "expected_strings_per_inverter": 1,
            "expected_inverters": 1,
            "panel_manufacturers": [
                {"manufacturer": "Jinko", "model": "Tiger Neo 605W",
                 "allowed_sn_regex": r"^4623\d{2}I\d{7}$"}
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
        f"/api/plants/{pid}/positions/generate", headers=headers,
        json={"string_id": pv["id"]},
    )
    for serial, pos in [(S1, 1), (S2, 2), (S4, 4)]:
        await _scan(client, pid, headers, serial, pos)
    return {"plant_id": pid, "headers": headers}


async def test_block_export_exact_bytes(client, export_plant):
    cp = export_plant
    resp = await client.get(f"/api/plants/{cp['plant_id']}/export", headers=cp["headers"])
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/csv")
    expected = (
        "INV1/STR1,T86\r\n"
        ",PV ModuleSN\r\n"
        f"1,{S1}\r\n"
        f"2,{S2}\r\n"
        "3,\r\n"
        f"4,{S4}\r\n"
        "5,\r\n"
    )
    assert resp.content == expected.encode("utf-8")


async def test_block_omit_missing(client, export_plant):
    cp = export_plant
    resp = await client.get(
        f"/api/plants/{cp['plant_id']}/export",
        headers=cp["headers"],
        params={"omit_missing": "true"},
    )
    text = resp.content.decode("utf-8")
    assert "3,\r\n" not in text  # gaps skipped
    assert "5,\r\n" not in text
    assert f"4,{S4}" in text


async def test_round_trip_block_byte_identical(client, export_plant, auth_headers):
    """PRD §14.5: export -> import -> re-export is byte-identical for the block format."""
    cp = export_plant
    original = (
        await client.get(f"/api/plants/{cp['plant_id']}/export", headers=cp["headers"])
    ).content

    headers = await auth_headers("admin")
    target = (
        await client.post(
            "/api/plants", headers=headers, json={"name": "RoundTrip", "code": "rt"}
        )
    ).json()["id"]

    imported = await client.post(
        f"/api/plants/{target}/import",
        headers=headers,
        params={"format": "block"},
        files={"file": ("export.csv", original, "text/csv")},
    )
    assert imported.status_code == 200, imported.text
    assert imported.json()["scans_created"] == 3

    re_exported = (
        await client.get(f"/api/plants/{target}/export", headers=headers)
    ).content
    assert re_exported == original


async def test_flat_export_format(client, export_plant):
    cp = export_plant
    resp = await client.get(
        f"/api/plants/{cp['plant_id']}/export",
        headers=cp["headers"],
        params={"format": "flat"},
    )
    text = resp.content.decode("utf-8")
    lines = text.split("\r\n")
    assert lines[0] == (
        "Inverter,String,Tracker,Position,Serial Number,Manufacturer,Model,Status,"
        "Scanned At,Scanned By,Entry Method,GPS Lat,GPS Lon,Photo URLs,Anomalies"
    )
    # First data row is INV1/STR1/pos1 with the derived Jinko manufacturer.
    assert lines[1].startswith(f"INV1,STR1,T86,1,{S1},Jinko,Tiger Neo 605W,installed,")


async def test_export_manifest(client, export_plant):
    cp = export_plant
    resp = await client.get(
        f"/api/plants/{cp['plant_id']}/export",
        headers=cp["headers"],
        params={"manifest": "true"},
    )
    body = resp.json()
    assert body["format"] == "block"
    assert body["scan_count"] == 3
    assert len(body["sha256"]) == 64


async def test_export_xlsx(client, export_plant):
    cp = export_plant
    resp = await client.get(
        f"/api/plants/{cp['plant_id']}/export",
        headers=cp["headers"],
        params={"filetype": "xlsx"},
    )
    assert resp.status_code == 200
    assert resp.content[:2] == b"PK"  # xlsx is a zip
    assert "spreadsheetml" in resp.headers["content-type"]


async def test_anomalies_export(client, export_plant):
    cp = export_plant
    # The scan at position 4 produced an out_of_sequence anomaly.
    resp = await client.get(
        f"/api/plants/{cp['plant_id']}/export/anomalies", headers=cp["headers"]
    )
    text = resp.content.decode("utf-8")
    assert text.startswith("Anomaly ID,Type,Severity,Detected At,")
    assert "out_of_sequence" in text


async def test_flat_xlsx(client, export_plant):
    cp = export_plant
    resp = await client.get(
        f"/api/plants/{cp['plant_id']}/export",
        headers=cp["headers"],
        params={"format": "flat", "filetype": "xlsx"},
    )
    assert resp.status_code == 200
    assert resp.content[:2] == b"PK"


async def test_flat_import_reconstructs(client, export_plant, auth_headers):
    cp = export_plant
    flat = (
        await client.get(
            f"/api/plants/{cp['plant_id']}/export",
            headers=cp["headers"],
            params={"format": "flat"},
        )
    ).content
    headers = await auth_headers("admin")
    target = (
        await client.post(
            "/api/plants", headers=headers, json={"name": "FlatRT", "code": "flatrt"}
        )
    ).json()["id"]
    imported = await client.post(
        f"/api/plants/{target}/import",
        headers=headers,
        params={"format": "flat"},
        files={"file": ("flat.csv", flat, "text/csv")},
    )
    assert imported.status_code == 200
    assert imported.json()["scans_created"] == 3
    scans = (await client.get(f"/api/plants/{target}/scans", headers=headers)).json()
    assert len(scans) == 3


async def test_import_requires_role(client, export_plant, auth_headers):
    tech = await auth_headers("technician")
    resp = await client.post(
        f"/api/plants/{export_plant['plant_id']}/import",
        headers=tech,
        params={"format": "block"},
        files={"file": ("x.csv", b"INV1/STR1,T86\r\n,PV ModuleSN\r\n1,X\r\n", "text/csv")},
    )
    assert resp.status_code == 403

#!/usr/bin/env python3
"""Seed a synthetic plant and simulate scans via the API (PRD §6 / §13 "simulated plant").

Creates a plant + spec + inverters/strings/positions, then bulk-loads scans. Scale it up
to ~50 MW with e.g. `--inverters 20 --strings 24 --panels 26` (~12,480 panels).

Run inside the backend container:
    docker compose exec -T backend python scripts/seed_synthetic.py --base http://localhost:8000
"""
from __future__ import annotations

import argparse
import uuid

import httpx


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000")
    ap.add_argument("--code", default="synthetic")
    ap.add_argument("--inverters", type=int, default=4)
    ap.add_argument("--strings", type=int, default=10, help="strings per inverter")
    ap.add_argument("--panels", type=int, default=26, help="panels per string")
    ap.add_argument("--email", default="admin@example.com")
    args = ap.parse_args()

    client = httpx.Client(base_url=args.base, timeout=120)
    token = client.post(
        "/api/auth/dev-login", json={"email": args.email, "role": "admin"}
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    plant = client.post(
        "/api/plants",
        headers=headers,
        json={"name": "Synthetic Plant", "code": args.code, "latitude": 40.18, "longitude": 44.51},
    ).json()
    plant_id = plant["id"]

    client.post(
        f"/api/plants/{plant_id}/specification",
        headers=headers,
        json={
            "expected_panels_per_string": args.panels,
            "expected_strings_per_inverter": args.strings,
            "expected_inverters": args.inverters,
            "panel_manufacturers": [
                {"manufacturer": "Jinko", "model": "Tiger Neo 605W",
                 "allowed_sn_regex": r"^4623\d{2}I\d{7}$"}
            ],
        },
    )

    serial_n = 3531000
    tracker_n = 80
    accepted = 0
    for i in range(1, args.inverters + 1):
        inv = client.post(
            f"/api/plants/{plant_id}/inverters",
            headers=headers,
            json={"code": f"INV{i}", "expected_string_count": args.strings},
        ).json()
        for s in range(1, args.strings + 1):
            tracker_n += 1
            pv = client.post(
                f"/api/plants/{plant_id}/strings",
                headers=headers,
                json={
                    "inverter_id": inv["id"], "code": f"STR{s}", "tracker_code": f"T{tracker_n}",
                    "expected_panel_count": args.panels,
                    "walk_order_index": (i - 1) * args.strings + s,
                },
            ).json()
            client.post(
                f"/api/plants/{plant_id}/positions/generate",
                headers=headers, json={"string_id": pv["id"]},
            )
            scans = []
            for p in range(1, args.panels + 1):
                serial_n += 1
                scans.append({
                    "client_id": str(uuid.uuid4()),
                    "position_ref": {"inverter": f"INV{i}", "string": f"STR{s}", "position": p},
                    "serial": f"462310I{serial_n:07d}",
                })
            resp = client.post(
                f"/api/plants/{plant_id}/scans/bulk", headers=headers, json={"scans": scans}
            ).json()
            accepted += resp["accepted"]

    stats = client.get(f"/api/plants/{plant_id}/stats", headers=headers).json()
    print(f"Seeded '{args.code}' ({plant_id}): {accepted} scans accepted; stats={stats}")


if __name__ == "__main__":
    main()

from __future__ import annotations


async def test_dev_login_and_me(client):
    resp = await client.post(
        "/api/auth/dev-login", json={"email": "lead@example.com", "role": "site_lead"}
    )
    assert resp.status_code == 200
    token = resp.json()["access_token"]

    me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    body = me.json()
    assert body["email"] == "lead@example.com"
    assert body["role"] == "site_lead"


async def test_protected_endpoint_requires_token(client):
    resp = await client.get("/api/auth/me")
    assert resp.status_code == 401


async def test_invalid_token_rejected(client):
    resp = await client.get(
        "/api/auth/me", headers={"Authorization": "Bearer not-a-real-token"}
    )
    assert resp.status_code == 401


async def test_dev_login_defaults_to_technician(client):
    resp = await client.post("/api/auth/dev-login", json={"email": "tech@example.com"})
    assert resp.status_code == 200
    me = await client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {resp.json()['access_token']}"},
    )
    assert me.json()["role"] == "technician"

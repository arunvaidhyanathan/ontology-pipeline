async def test_login_rejects_bad_password(client):
    r = await client.post("/api/v1/auth/login", json={"username": "manager", "password": "nope"})
    assert r.status_code == 401
    assert r.json()["code"] == "invalid_credentials"


async def test_me_returns_roles(client, token):
    r = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["roles"] == ["CASE_MANAGER"]


async def test_users_needs_admin(client, token):
    r = await client.get("/api/v1/auth/users", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 403


async def test_requires_token(client):
    r = await client.get("/api/v1/auth/me")
    assert r.status_code == 401

from app.tests.conftest import PASSWORD, auth, register


async def test_register_login_me(client):
    h = await register(client)
    me = await client.get("/api/v1/users/me", headers=auth(h))
    assert me.status_code == 200 and me.json()["email"] == "alice@example.com" and me.json()["role"] == "user"
    assert "password" not in me.text
    r = await client.post("/api/v1/auth/login", json={"email": "ALICE@example.com", "password": PASSWORD})
    assert r.status_code == 200 and r.json()["access_token"]


async def test_duplicate_and_bad_credentials(client):
    await register(client)
    dup = await client.post("/api/v1/auth/register", json={"name": "A", "email": "alice@example.com", "password": PASSWORD})
    assert dup.status_code == 409
    bad = await client.post("/api/v1/auth/login", json={"email": "alice@example.com", "password": "wrong-password"})
    assert bad.status_code == 401
    weak = await client.post("/api/v1/auth/register", json={"name": "B", "email": "b@example.com", "password": "short"})
    assert weak.status_code == 422


async def test_protected_routes_need_token(client):
    assert (await client.get("/api/v1/projects")).status_code == 401
    assert (await client.get("/api/v1/projects", headers={"Authorization": "Bearer nonsense"})).status_code == 401


async def test_refresh_rotation_and_logout(client):
    h = await register(client)
    r1 = await client.post("/api/v1/auth/refresh", json={"refresh_token": h["_refresh"]})
    assert r1.status_code == 200
    reuse = await client.post("/api/v1/auth/refresh", json={"refresh_token": h["_refresh"]})
    assert reuse.status_code == 401  # rotated: old token is dead
    new_refresh = r1.json()["refresh_token"]
    assert (await client.post("/api/v1/auth/logout", json={"refresh_token": new_refresh})).status_code == 200
    assert (await client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh})).status_code == 401


async def test_access_token_cannot_be_used_as_refresh(client):
    h = await register(client)
    r = await client.post("/api/v1/auth/refresh", json={"refresh_token": h["Authorization"].split()[1]})
    assert r.status_code == 401


async def test_password_reset_flow(client):
    await register(client)
    r = await client.post("/api/v1/auth/forgot-password", json={"email": "alice@example.com"})
    token = r.json()["reset_token"]
    assert token
    unknown = await client.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.com"})
    assert unknown.json()["reset_token"] is None and unknown.status_code == 200  # no account enumeration
    ok = await client.post("/api/v1/auth/reset-password", json={"token": token, "new_password": "An0ther-Passw0rd"})
    assert ok.status_code == 200
    assert (await client.post("/api/v1/auth/reset-password", json={"token": token, "new_password": "An0ther-Passw0rd"})).status_code == 400
    assert (await client.post("/api/v1/auth/login", json={"email": "alice@example.com", "password": "An0ther-Passw0rd"})).status_code == 200


async def test_profile_update_and_password_change(client):
    h = await register(client)
    r = await client.patch("/api/v1/users/me", headers=auth(h), json={"name": "Alice B", "organization": "ACME"})
    assert r.json()["name"] == "Alice B" and r.json()["organization"] == "ACME"
    bad = await client.post("/api/v1/users/me/password", headers=auth(h), json={"current_password": "nope-nope-nope", "new_password": "Brand-New-Pass1"})
    assert bad.status_code == 400
    ok = await client.post("/api/v1/users/me/password", headers=auth(h), json={"current_password": PASSWORD, "new_password": "Brand-New-Pass1"})
    assert ok.status_code == 200


async def test_registration_can_be_disabled_by_admin(client):
    from app.tests.conftest import make_admin

    admin = await register(client, "root@example.com", "Root")
    await make_admin(client, admin)
    s = await client.put("/api/v1/admin/settings", headers=auth(admin), json={"registration_enabled": False, "max_projects_per_user": 5})
    assert s.status_code == 200
    r = await client.post("/api/v1/auth/register", json={"name": "N", "email": "n@example.com", "password": PASSWORD})
    assert r.status_code == 403

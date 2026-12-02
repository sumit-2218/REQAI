from app.tests.conftest import auth, create_project, generate, make_admin, register


async def test_admin_endpoints_require_admin(client):
    u = await register(client, "u@example.com")
    for path in ("/stats", "/users", "/projects", "/ai/usage", "/ai/health", "/errors", "/settings"):
        assert (await client.get(f"/api/v1/admin{path}", headers=auth(u))).status_code == 403, path
    assert (await client.get("/api/v1/admin/stats")).status_code == 401


async def test_admin_user_management_and_monitoring(client):
    admin, user = await register(client, "root@example.com"), await register(client, "u@example.com")
    await make_admin(client, admin)
    users = (await client.get("/api/v1/admin/users", headers=auth(admin))).json()
    assert {u["email"] for u in users} == {"root@example.com", "u@example.com"} and "password_hash" not in str(users)
    p = await create_project(client, user)
    await generate(client, user, p["id"], "requirements")
    stats = (await client.get("/api/v1/admin/stats", headers=auth(admin))).json()
    assert stats["users"] == 2 and stats["projects"] == 1 and stats["ai_requests"] >= 3
    usage = (await client.get("/api/v1/admin/ai/usage", headers=auth(admin))).json()
    assert usage["summary"] and usage["recent"][0]["provider"] == "mock"
    projects = (await client.get("/api/v1/admin/projects", headers=auth(admin))).json()
    assert projects[0]["owner_email"] == "u@example.com" and "idea" not in projects[0]  # metadata only
    assert (await client.get("/api/v1/admin/ai/health", headers=auth(admin))).json()["loaded"] is True
    # deactivate -> user locked out; admin cannot demote self
    uid = next(u["id"] for u in users if u["email"] == "u@example.com")
    assert (await client.patch(f"/api/v1/admin/users/{uid}", headers=auth(admin), json={"is_active": False})).json()["is_active"] is False
    assert (await client.get("/api/v1/users/me", headers=auth(user))).status_code == 401
    assert (await client.post("/api/v1/auth/login", json={"email": "u@example.com", "password": "Str0ng-Passw0rd!"})).status_code == 403
    assert (await client.patch(f"/api/v1/admin/users/{admin['_id']}", headers=auth(admin), json={"role": "user"})).status_code == 400
    assert (await client.delete(f"/api/v1/admin/users/{uid}", headers=auth(admin))).status_code == 200
    assert await client.db["projects"].count_documents({}) == 0  # their projects were removed too


async def test_ai_failures_are_logged_for_admin(client):
    admin, user = await register(client, "root@example.com"), await register(client, "u@example.com")
    await make_admin(client, admin)
    p = await create_project(client, user)
    client.app.state.orchestrator.provider.__class__ = type("Broken", (client.app.state.orchestrator.provider.__class__,), {"_reply": lambda self, m: "garbage"})
    j = await generate(client, user, p["id"], "requirements")
    assert j["status"] == "failed" and "Nothing was saved" in j["error"] and "garbage" not in j["error"]
    assert (await client.get(f"/api/v1/projects/{p['id']}/requirements", headers=auth(user))).json()["functional"] == []  # invalid output was not stored
    errs = (await client.get("/api/v1/admin/errors", headers=auth(admin))).json()
    assert errs and "garbage" in errs[0]["details"]


async def test_support_ticket_flow(client):
    admin, user, other = await register(client, "root@example.com"), await register(client, "u@example.com"), await register(client, "o@example.com")
    await make_admin(client, admin)
    t = (await client.post("/api/v1/support/tickets", headers=auth(user), json={"subject": "Cannot export", "description": "PDF export fails", "category": "bug"})).json()
    assert t["status"] == "open"
    assert (await client.get(f"/api/v1/support/tickets/{t['id']}", headers=auth(other))).status_code == 404
    assert (await client.get("/api/v1/support/tickets", headers=auth(other))).json() == []
    assert len((await client.get("/api/v1/support/tickets?all=true", headers=auth(admin))).json()) == 1
    assert (await client.get("/api/v1/support/tickets?all=true", headers=auth(user))).json()[0]["id"] == t["id"]
    r = (await client.post(f"/api/v1/support/tickets/{t['id']}/messages", headers=auth(admin), json={"content": "Looking into it"})).json()
    assert r["status"] == "in_progress" and r["messages"][0]["is_staff"] is True
    assert (await client.patch(f"/api/v1/support/tickets/{t['id']}", headers=auth(user), json={"status": "resolved"})).status_code == 403
    assert (await client.patch(f"/api/v1/support/tickets/{t['id']}", headers=auth(admin), json={"status": "resolved"})).json()["status"] == "resolved"
    again = (await client.post(f"/api/v1/support/tickets/{t['id']}/messages", headers=auth(user), json={"content": "Still broken"})).json()
    assert again["status"] == "open" and len(again["messages"]) == 2
    assert (await client.patch(f"/api/v1/support/tickets/{t['id']}", headers=auth(user), json={"status": "closed"})).json()["status"] == "closed"
    assert (await client.post(f"/api/v1/support/tickets/{t['id']}/messages", headers=auth(user), json={"content": "x"})).status_code == 409

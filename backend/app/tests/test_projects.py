from app.tests.conftest import auth, create_project, generate, register


async def test_project_crud_search_filter(client):
    h = await register(client)
    p = await create_project(client, h, "Alpha")
    await create_project(client, h, "Beta")
    assert len((await client.get("/api/v1/projects", headers=auth(h))).json()) == 2
    assert [x["name"] for x in (await client.get("/api/v1/projects?search=alp", headers=auth(h))).json()] == ["Alpha"]
    upd = await client.patch(f"/api/v1/projects/{p['id']}", headers=auth(h), json={"status": "in_progress", "domain": "Education"})
    assert upd.json()["status"] == "in_progress" and upd.json()["domain"] == "Education"
    assert [x["name"] for x in (await client.get("/api/v1/projects?status=in_progress", headers=auth(h))).json()] == ["Alpha"]
    assert (await client.delete(f"/api/v1/projects/{p['id']}", headers=auth(h))).status_code == 200
    assert (await client.get(f"/api/v1/projects/{p['id']}", headers=auth(h))).status_code == 404


async def test_project_isolation_between_users(client):
    a, b = await register(client, "a@example.com"), await register(client, "b@example.com")
    p = await create_project(client, a)
    pid = p["id"]
    assert (await client.get("/api/v1/projects", headers=auth(b))).json() == []
    for method, url in [("get", ""), ("delete", ""), ("get", "/requirements"), ("get", "/conversations"), ("get", "/artifacts/architecture"), ("get", "/documents"), ("get", "/versions"), ("get", "/traceability")]:
        r = await getattr(client, method)(f"/api/v1/projects/{pid}{url}", headers=auth(b))
        assert r.status_code == 404, (method, url, r.status_code)
    assert (await client.post(f"/api/v1/projects/{pid}/generate/requirements", headers=auth(b), json={})).status_code == 404
    assert (await client.patch(f"/api/v1/projects/{pid}", headers=auth(b), json={"name": "hacked"})).status_code == 404


async def test_duplicate_and_cascade_delete(client):
    h = await register(client)
    p = await create_project(client, h)
    j = await generate(client, h, p["id"], "requirements")
    assert j["status"] == "succeeded", j
    dup = (await client.post(f"/api/v1/projects/{p['id']}/duplicate", headers=auth(h))).json()
    assert dup["name"].endswith("(copy)") and dup["id"] != p["id"]
    reqs = (await client.get(f"/api/v1/projects/{dup['id']}/requirements", headers=auth(h))).json()
    assert len(reqs["functional"]) >= 1
    await client.delete(f"/api/v1/projects/{p['id']}", headers=auth(h))
    assert await client.db["requirements"].count_documents({"project_id": p["id"]}) == 0
    assert await client.db["requirements"].count_documents({"project_id": dup["id"]}) > 0


async def test_dashboard(client):
    h = await register(client)
    p = await create_project(client, h)
    await generate(client, h, p["id"], "requirements")
    d = (await client.get("/api/v1/dashboard", headers=auth(h))).json()
    assert d["total_projects"] == 1 and d["requirements"]["total"] >= 3 and d["recent_activity"] and d["recent_projects"][0]["progress"] > 0


async def test_project_limit_setting(client):
    from app.tests.conftest import make_admin

    admin = await register(client, "root@example.com")
    await make_admin(client, admin)
    await client.put("/api/v1/admin/settings", headers=auth(admin), json={"max_projects_per_user": 1})
    await create_project(client, admin)
    r = await client.post("/api/v1/projects", headers=auth(admin), json={"name": "X", "idea": "y"})
    assert r.status_code == 409

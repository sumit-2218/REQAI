"""End-to-end workflow through the REST API using the deterministic mock provider."""
from app.tests.conftest import auth, create_project, generate, register

API = "/api/v1/projects"


async def test_full_workflow(client):
    h = await register(client)
    pid = (await create_project(client, h))["id"]
    A = auth(h)

    # downstream generation is blocked until requirements exist
    blocked = await client.post(f"{API}/{pid}/generate/tech_stack", headers=A, json={})
    assert blocked.status_code == 409

    j = await generate(client, h, pid, "requirements")
    assert j["status"] == "succeeded", j
    reqs = (await client.get(f"{API}/{pid}/requirements", headers=A)).json()
    fr, nfr = reqs["functional"], reqs["non_functional"]
    assert [r["req_id"] for r in fr][:2] == ["FR-001", "FR-002"] and nfr[0]["req_id"] == "NFR-001"
    assert reqs["analysis"]["actors"] and all(r["acceptance_criteria"] for r in fr)

    # review: approve one, edit one, add one manually
    r1 = fr[0]
    assert (await client.patch(f"{API}/{pid}/requirements/{r1['id']}", headers=A, json={"status": "approved"})).json()["status"] == "approved"
    edited = await client.patch(f"{API}/{pid}/requirements/{fr[1]['id']}", headers=A, json={"title": "Edited title", "priority": "Low"})
    assert edited.json()["title"] == "Edited title" and edited.json()["priority"] == "Low"
    added = (await client.post(f"{API}/{pid}/requirements", headers=A, json={"kind": "functional", "title": "Manual req", "acceptance_criteria": ["x"]})).json()
    assert added["req_id"] == "FR-004" and added["source"] == "manual"

    # regeneration keeps approved + manual requirements
    j = await generate(client, h, pid, "requirements")
    assert j["status"] == "succeeded" and j["metrics"]["kept"] == 2
    reqs = (await client.get(f"{API}/{pid}/requirements", headers=A)).json()
    ids = {r["req_id"]: r for r in reqs["functional"]}
    assert ids["FR-001"]["status"] == "approved" and "FR-004" in ids
    assert len([r for r in reqs["functional"] if r["title"] == r1["title"]]) == 1  # no duplicate of the approved one

    # clarifications
    assert (await generate(client, h, pid, "clarifications"))["status"] == "succeeded"
    cl = (await client.get(f"{API}/{pid}/clarifications", headers=A)).json()
    assert len(cl) == 2 and cl[0]["status"] == "open"
    ans = await client.patch(f"{API}/{pid}/clarifications/{cl[0]['id']}", headers=A, json={"answer": "About 500 users"})
    assert ans.json()["status"] == "answered" and ans.json()["answered_at"]
    # asking again does not repeat answered / open questions
    assert (await generate(client, h, pid, "clarifications"))["status"] == "failed"

    # technical design chain
    for task in ("tech_stack", "architecture", "database_design", "api_design", "behavior", "test_cases"):
        j = await generate(client, h, pid, task)
        assert j["status"] == "succeeded", (task, j)
    for t in ("tech_stack", "architecture", "database_design", "api_design", "behavior", "test_cases"):
        a = (await client.get(f"{API}/{pid}/artifacts/{t}", headers=A)).json()
        assert a["data"] and a["version"] == 1 and a["stale"] is False

    arch = (await client.get(f"{API}/{pid}/artifacts/architecture/diagram", headers=A)).json()
    assert arch["architecture"].startswith("flowchart")
    assert (await client.get(f"{API}/{pid}/artifacts/database_design/diagram", headers=A)).json()["er"].startswith("erDiagram")
    assert (await client.get(f"{API}/{pid}/artifacts/behavior/diagram", headers=A)).json()["state"].startswith("stateDiagram")
    spec = (await client.get(f"{API}/{pid}/artifacts/api_design/openapi", headers=A)).json()
    assert spec["openapi"].startswith("3.") and spec["paths"]
    assert (await client.post(f"{API}/{pid}/artifacts/behavior/validate", headers=A)).json()["valid"] is True

    api = (await client.get(f"{API}/{pid}/artifacts/api_design", headers=A)).json()["data"]
    assert [e["id"] for e in api["endpoints"]] == ["API-001", "API-002"]  # ids assigned
    assert all(set(e["requirement_ids"]) <= {r["req_id"] for r in reqs["functional"]} for e in api["endpoints"])  # only valid requirement ids

    # traceability
    assert (await generate(client, h, pid, "traceability"))["status"] == "succeeded"
    m = (await client.get(f"{API}/{pid}/traceability", headers=A)).json()
    assert m["rows"] and m["coverage"]["overall"] > 0
    row = next(r for r in m["rows"] if r["req_id"] == "FR-001")
    assert row["behaviors"] and row["apis"] and row["entities"] and row["tests"]
    imp = (await client.get(f"{API}/{pid}/traceability/impact/FR-001", headers=A)).json()
    assert imp["tests"] and imp["apis"]
    assert (await client.get(f"{API}/{pid}/traceability/impact/FR-999", headers=A)).status_code == 404

    # editing a requirement marks downstream artifacts stale; regenerating clears it
    current_fr = (await client.get(f"{API}/{pid}/requirements", headers=A)).json()["functional"]
    await client.patch(f"{API}/{pid}/requirements/{current_fr[0]['id']}", headers=A, json={"description": "Changed"})
    assert (await client.get(f"{API}/{pid}/artifacts/api_design", headers=A)).json()["stale"] is True
    assert (await client.get(f"{API}/{pid}/requirements", headers=A)).json()["stale"] is True
    await generate(client, h, pid, "api_design")
    assert (await client.get(f"{API}/{pid}/artifacts/api_design", headers=A)).json()["stale"] is False

    # documents
    for dt in ("srs", "architecture", "database", "api", "behavior", "tests"):
        d = await client.post(f"{API}/{pid}/documents", headers=A, json={"doc_type": dt})
        assert d.status_code == 201, (dt, d.text)
        assert d.json()["markdown"].startswith("# ")
    srs = (await client.get(f"{API}/{pid}/documents", headers=A)).json()
    srs_id = next(d["id"] for d in srs if d["doc_type"] == "srs")
    for fmt, magic in (("pdf", b"%PDF"), ("docx", b"PK"), ("md", b"# "), ("json", b"{")):
        r = await client.get(f"{API}/{pid}/documents/{srs_id}/export?format={fmt}", headers=A)
        assert r.status_code == 200 and r.content.startswith(magic), fmt
        assert "attachment" in r.headers["content-disposition"]

    # versions: compare + restore requirements
    vs = (await client.get(f"{API}/{pid}/versions?type=requirements", headers=A)).json()
    assert len(vs) >= 4
    oldest = vs[-1]
    cmp = (await client.get(f"{API}/{pid}/versions/{oldest['id']}/compare?to=current", headers=A)).json()
    assert cmp["changes"] and isinstance(cmp["affected"], list)
    assert (await client.post(f"{API}/{pid}/versions/{oldest['id']}/restore", headers=A)).status_code == 200
    after = (await client.get(f"{API}/{pid}/requirements", headers=A)).json()
    assert after["functional"]
    changes = (await client.get(f"{API}/{pid}/requirements/changes", headers=A)).json()
    assert any(c["action"] == "restored" for c in changes) and any(c["action"] == "generated" for c in changes)


async def test_approved_requirements_overwritten_only_with_confirmation(client):
    h = await register(client)
    pid = (await create_project(client, h))["id"]
    A = auth(h)
    await generate(client, h, pid, "requirements")
    reqs = (await client.get(f"{API}/{pid}/requirements", headers=A)).json()
    await client.post(f"{API}/{pid}/requirements/bulk-status", headers=A, json={"status": "approved"})
    await generate(client, h, pid, "requirements")
    kept = (await client.get(f"{API}/{pid}/requirements", headers=A)).json()
    assert {r["id"] for r in kept["functional"]} == {r["id"] for r in reqs["functional"]}  # nothing replaced
    await generate(client, h, pid, "requirements", {"overwrite_approved": True})
    over = (await client.get(f"{API}/{pid}/requirements", headers=A)).json()
    assert {r["id"] for r in over["functional"]}.isdisjoint({r["id"] for r in reqs["functional"]})
    assert all(r["status"] == "draft" for r in over["functional"])


async def test_manual_artifact_edit_is_validated_and_versioned(client):
    h = await register(client)
    pid = (await create_project(client, h))["id"]
    A = auth(h)
    await generate(client, h, pid, "requirements")
    await generate(client, h, pid, "architecture")
    art = (await client.get(f"{API}/{pid}/artifacts/architecture", headers=A)).json()
    data = art["data"]
    data["connections"].append({"source": "web", "target": "ghost", "protocol": "x", "description": "bad"})
    bad = await client.put(f"{API}/{pid}/artifacts/architecture", headers=A, json={"data": data})
    assert bad.status_code == 422 and "unknown component" in bad.json()["detail"]
    junk = await client.put(f"{API}/{pid}/artifacts/architecture", headers=A, json={"data": {"components": []}})
    assert junk.status_code == 422
    data["connections"].pop()
    data["summary"] = "Edited by the user"
    ok = await client.put(f"{API}/{pid}/artifacts/architecture", headers=A, json={"data": data, "note": "tweak"})
    assert ok.status_code == 200 and ok.json()["version"] == 2 and ok.json()["data"]["summary"] == "Edited by the user"
    vs = (await client.get(f"{API}/{pid}/versions?type=architecture", headers=A)).json()
    assert [v["source"] for v in vs] == ["user", "ai"]
    first = vs[1]
    assert (await client.post(f"{API}/{pid}/versions/{first['id']}/restore", headers=A)).status_code == 200
    assert (await client.get(f"{API}/{pid}/artifacts/architecture", headers=A)).json()["data"]["summary"] != "Edited by the user"


async def test_requirement_refine_returns_proposal_without_saving(client):
    h = await register(client)
    pid = (await create_project(client, h))["id"]
    A = auth(h)
    await generate(client, h, pid, "requirements")
    r = (await client.get(f"{API}/{pid}/requirements", headers=A)).json()["functional"][0]
    res = await client.post(f"{API}/{pid}/requirements/{r['id']}/refine", headers=A, json={"instruction": "make it more testable"})
    assert res.status_code == 200 and res.json()["proposal"]["title"]
    same = (await client.get(f"{API}/{pid}/requirements", headers=A)).json()["functional"][0]
    assert same["title"] == r["title"]  # nothing applied until the user accepts


async def test_duplicate_job_is_not_started_twice(client):
    import asyncio

    client.app.state.orchestrator.provider.delay = 0.05  # keep the first job running while the second request arrives
    h = await register(client)
    pid = (await create_project(client, h))["id"]
    a = await client.post(f"{API}/{pid}/generate/requirements", headers=auth(h), json={})
    b = await client.post(f"{API}/{pid}/generate/requirements", headers=auth(h), json={})
    assert a.json()["id"] == b.json()["id"]
    unknown = await client.post(f"{API}/{pid}/generate/nonsense", headers=auth(h), json={})
    assert unknown.status_code == 404
    for _ in range(400):  # let the job finish so no task is left pending
        j = (await client.get(f"{API}/{pid}/jobs/{a.json()['id']}", headers=auth(h))).json()
        if j["status"] in ("succeeded", "failed"):
            break
        await asyncio.sleep(0.02)
    assert j["status"] == "succeeded"

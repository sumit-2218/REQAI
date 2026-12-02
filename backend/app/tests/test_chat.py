import json

from app.tests.conftest import auth, create_project, generate, register

API = "/api/v1/projects"


async def _conv(client, h, pid):
    return (await client.post(f"{API}/{pid}/conversations", headers=auth(h), json={})).json()


async def test_conversation_lifecycle_and_history(client):
    h = await register(client)
    pid = (await create_project(client, h))["id"]
    c = await _conv(client, h, pid)
    r = await client.post(f"{API}/{pid}/conversations/{c['id']}/messages", headers=auth(h), json={"content": "How should overdue books be handled?"})
    assert r.status_code == 200 and r.json()["role"] == "assistant"
    msgs = (await client.get(f"{API}/{pid}/conversations/{c['id']}/messages", headers=auth(h))).json()
    assert [m["role"] for m in msgs] == ["user", "assistant"]
    titled = (await client.get(f"{API}/{pid}/conversations", headers=auth(h))).json()[0]
    assert titled["title"].startswith("How should overdue")  # auto title from the first message
    ren = await client.patch(f"{API}/{pid}/conversations/{c['id']}", headers=auth(h), json={"title": "Fines"})
    assert ren.json()["title"] == "Fines"
    assert (await client.delete(f"{API}/{pid}/conversations/{c['id']}/messages/{msgs[0]['id']}", headers=auth(h))).status_code == 200
    assert (await client.delete(f"{API}/{pid}/conversations/{c['id']}", headers=auth(h))).status_code == 200
    assert (await client.get(f"{API}/{pid}/conversations/{c['id']}/messages", headers=auth(h))).status_code == 404


async def test_streaming_sse(client):
    h = await register(client)
    pid = (await create_project(client, h))["id"]
    c = await _conv(client, h, pid)
    async with client.stream("POST", f"{API}/{pid}/conversations/{c['id']}/stream", headers=auth(h), json={"content": "hello"}) as r:
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
        events = [json.loads(line[6:]) for line in (await r.aread()).decode().splitlines() if line.startswith("data: ")]
    kinds = [e["type"] for e in events]
    assert kinds[0] == "user_message" and "token" in kinds and kinds[-1] == "done"
    streamed = "".join(e["text"] for e in events if e["type"] == "token")
    assert events[-1]["message"]["content"].strip() == streamed.strip()
    msgs = (await client.get(f"{API}/{pid}/conversations/{c['id']}/messages", headers=auth(h))).json()
    assert len(msgs) == 2 and msgs[1]["meta"]["completion_tokens"] > 0


async def test_chat_is_isolated_per_user_and_uses_project_context(client):
    a, b = await register(client, "a@example.com"), await register(client, "b@example.com")
    pid = (await create_project(client, a))["id"]
    c = await _conv(client, a, pid)
    assert (await client.post(f"{API}/{pid}/conversations/{c['id']}/messages", headers=auth(b), json={"content": "hi"})).status_code == 404
    assert (await client.get(f"{API}/{pid}/decisions", headers=auth(b))).status_code == 404


async def test_decisions_saved_and_listed(client):
    h = await register(client)
    pid = (await create_project(client, h))["id"]
    c = await _conv(client, h, pid)
    m = (await client.post(f"{API}/{pid}/conversations/{c['id']}/messages", headers=auth(h), json={"content": "Should we support SMS?"})).json()
    d = await client.post(f"{API}/{pid}/decisions", headers=auth(h), json={"text": "No SMS in v1", "source_message_id": m["id"]})
    assert d.status_code == 201
    assert (await client.post(f"{API}/{pid}/decisions", headers=auth(h), json={"text": "x", "source_message_id": "missing"})).status_code == 404
    assert [x["text"] for x in (await client.get(f"{API}/{pid}/decisions", headers=auth(h))).json()] == ["No SMS in v1"]
    assert (await client.delete(f"{API}/{pid}/decisions/{d.json()['id']}", headers=auth(h))).status_code == 200


async def test_decisions_feed_generation_context(client):
    from app.services import context_service

    h = await register(client)
    p = await create_project(client, h)
    await client.post(f"{API}/{p['id']}/decisions", headers=auth(h), json={"text": "Use barcode scanners"})
    proj = await client.db["projects"].find_one({"_id": p["id"]})
    ctx = await context_service.build_context(client.db, proj, query="barcode")
    assert ctx.decisions == ["Use barcode scanners"]

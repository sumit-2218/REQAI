import asyncio

import httpx
import pytest
import pytest_asyncio

from app.ai.mock_provider import MockProvider
from app.core.config import Settings
from app.main import create_app
from app.tests.fake_db import FakeDB

PASSWORD = "Str0ng-Passw0rd!"


@pytest.fixture
def settings():
    return Settings(env="development", jwt_secret="test-secret-" + "x" * 40, ai_provider="mock", ai_preload=False, dev_expose_reset_token=True, mongodb_db="test", ai_max_retries=2)


@pytest_asyncio.fixture
async def client(settings):
    db = FakeDB()
    app = create_app(settings, db=db, provider=MockProvider())
    app.state.rate_limit_enabled = False
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        c.app, c.db = app, db
        yield c


async def register(client, email="alice@example.com", name="Alice") -> dict:
    r = await client.post("/api/v1/auth/register", json={"name": name, "email": email, "password": PASSWORD})
    assert r.status_code == 201, r.text
    body = r.json()
    return {"Authorization": f"Bearer {body['access_token']}", "_refresh": body["refresh_token"], "_id": body["user"]["id"]}


def auth(h: dict) -> dict:
    return {"Authorization": h["Authorization"]}


async def make_admin(client, headers: dict) -> None:
    await client.db["users"].update_one({"_id": headers["_id"]}, {"$set": {"role": "admin"}})


async def create_project(client, h, name="Library App") -> dict:
    r = await client.post("/api/v1/projects", headers=auth(h), json={"name": name, "idea": "A library management system for small libraries", "project_type": "Web application"})
    assert r.status_code == 201, r.text
    return r.json()


async def generate(client, h, pid: str, task: str, body: dict | None = None) -> dict:
    r = await client.post(f"/api/v1/projects/{pid}/generate/{task}", headers=auth(h), json=body or {})
    assert r.status_code == 202, r.text
    job_id = r.json()["id"]
    for _ in range(400):
        j = (await client.get(f"/api/v1/projects/{pid}/jobs/{job_id}", headers=auth(h))).json()
        if j["status"] in ("succeeded", "failed"):
            return j
        await asyncio.sleep(0.01)
    raise AssertionError("job did not finish")

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import admin_user, get_db, get_orch
from app.repositories import AiUsage, ErrorLogs, Jobs, PlatformSettings, Projects, Tickets, Users
from app.schemas.api import AdminUserUpdateIn, ProjectOut, SettingsIn, UserOut
from app.schemas.common import Ok
from app.services import project_service

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(admin_user)])


@router.get("/stats")
async def stats(db=Depends(get_db)):
    users, projects = Users(db), Projects(db)
    usage = await AiUsage(db).find({}, sort=[("created_at", -1)], limit=500)
    ok = [u for u in usage if u["success"]]
    return {"users": await users.count(), "active_users": await users.count({"is_active": True}), "admins": await users.count({"role": "admin"}), "projects": await projects.count(),
            "open_tickets": await Tickets(db).count({"status": {"$in": ["open", "in_progress"]}}),
            "ai_requests": sum(int(u.get("calls", 1)) for u in usage), "ai_failures": len(usage) - len(ok),
            "avg_latency_s": round(sum(u["latency_s"] for u in ok) / len(ok), 2) if ok else None, "errors_logged": await ErrorLogs(db).count(),
            "running_jobs": await Jobs(db).count({"status": {"$in": ["queued", "running"]}})}


@router.get("/users", response_model=list[UserOut])
async def list_users(db=Depends(get_db)):
    return await Users(db).find({}, sort=[("created_at", -1)])


@router.patch("/users/{uid}", response_model=UserOut)
async def update_user(uid: str, body: AdminUserUpdateIn, admin: dict = Depends(admin_user), db=Depends(get_db)):
    if uid == admin["id"] and (body.is_active is False or body.role == "user"):
        raise HTTPException(400, "You cannot deactivate or demote your own account")
    fields = {k: v for k, v in body.model_dump().items() if v is not None}
    u = await Users(db).update(uid, fields) if fields else await Users(db).get(uid)
    if not u:
        raise HTTPException(404, "User not found")
    return u


@router.delete("/users/{uid}", response_model=Ok)
async def delete_user(uid: str, admin: dict = Depends(admin_user), db=Depends(get_db)):
    if uid == admin["id"]:
        raise HTTPException(400, "You cannot delete your own account")
    for p in await Projects(db).find({"owner_id": uid}):
        await project_service.delete(db, p)
    if not await Users(db).delete(uid):
        raise HTTPException(404, "User not found")
    return Ok()


@router.get("/projects")
async def list_projects(db=Depends(get_db)):
    """Metadata only: administrators can monitor projects but not read their content."""
    projects = await Projects(db).find({}, sort=[("updated_at", -1)], limit=200)
    owners = {u["id"]: u for u in await Users(db).find({})}
    pm = await project_service.progress_map(db, [p["id"] for p in projects])
    return [{"id": p["id"], "name": p["name"], "status": p["status"], "project_type": p["project_type"], "owner_email": owners.get(p["owner_id"], {}).get("email", ""),
             "progress": pm[p["id"]]["percent"], "created_at": p["created_at"], "updated_at": p["updated_at"]} for p in projects]


@router.get("/ai/usage")
async def ai_usage(db=Depends(get_db)):
    rows = await AiUsage(db).find({}, sort=[("created_at", -1)], limit=100)
    by_task: dict[str, dict] = {}
    for r in rows:
        t = by_task.setdefault(r["task"], {"task": r["task"], "requests": 0, "failures": 0, "latency_total": 0.0, "tokens": 0})
        t["requests"] += 1
        t["failures"] += 0 if r["success"] else 1
        t["latency_total"] += r["latency_s"]
        t["tokens"] += r["completion_tokens"]
    summary = [{"task": t["task"], "requests": t["requests"], "failures": t["failures"], "avg_latency_s": round(t["latency_total"] / t["requests"], 2), "completion_tokens": t["tokens"]} for t in by_task.values()]
    return {"summary": summary, "recent": [{k: r.get(k) for k in ("id", "task", "provider", "model", "latency_s", "prompt_tokens", "completion_tokens", "tokens_per_s", "success", "error", "rss_mb", "created_at")} for r in rows]}


@router.get("/ai/health")
async def ai_health(orch=Depends(get_orch)):
    return orch.health()


@router.get("/errors")
async def errors(db=Depends(get_db)):
    return [{k: e.get(k) for k in ("id", "where", "error", "details", "created_at")} for e in await ErrorLogs(db).find({}, sort=[("created_at", -1)], limit=100)]


@router.get("/settings")
async def get_settings(db=Depends(get_db)):
    return {**SettingsIn().model_dump(), **await PlatformSettings(db).get_all()}


@router.put("/settings")
async def put_settings(body: SettingsIn, db=Depends(get_db), orch=Depends(get_orch)):
    values = body.model_dump()
    await PlatformSettings(db).save(values)
    orch.overrides = {k: values[k] for k in ("ai_max_new_tokens_json", "ai_temperature_json", "ai_max_new_tokens_chat", "ai_temperature_chat")}
    return values

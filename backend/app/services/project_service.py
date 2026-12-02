import re

from fastapi import HTTPException

from app.repositories import PROJECT_COLLECTIONS, Artifacts, Clarifications, Documents, PlatformSettings, Projects, Requirements, new_id, utcnow
from app.services import artifact_service

PIPELINE = ["requirements", "approved", "delivery_plan", "tech_stack", "architecture", "database_design", "api_design", "behavior", "test_cases", "documents"]


async def get_owned(db, project_id: str, user_id: str) -> dict:
    p = await Projects(db).get(project_id, owner_id=user_id)
    if not p:
        raise HTTPException(404, "Project not found")
    return p


async def progress_map(db, project_ids: list[str]) -> dict[str, dict]:
    if not project_ids:
        return {}
    flt = {"project_id": {"$in": project_ids}}
    arts = await Artifacts(db).find(flt)
    reqs = await Requirements(db).find(flt)
    docs = await Documents(db).find(flt)
    out = {}
    for pid in project_ids:
        done = {k: False for k in PIPELINE}
        pr = [r for r in reqs if r["project_id"] == pid]
        done["requirements"] = any(r["kind"] == "functional" for r in pr)
        done["approved"] = any(r["status"] == "approved" for r in pr)
        for a in arts:
            if a["project_id"] == pid and a["type"] in done:
                done[a["type"]] = True
        done["documents"] = any(d["project_id"] == pid for d in docs)
        out[pid] = {"steps": done, "percent": round(100 * sum(done.values()) / len(PIPELINE)),
                    "requirements_total": len(pr), "requirements_approved": sum(1 for r in pr if r["status"] == "approved")}
    return out


async def with_progress(db, projects: list[dict]) -> list[dict]:
    pm = await progress_map(db, [p["id"] for p in projects])
    return [{**p, "progress": pm[p["id"]]["percent"]} for p in projects]


async def list_projects(db, user_id: str, search: str | None, status: str | None, project_type: str | None, sort: str) -> list[dict]:
    flt: dict = {"owner_id": user_id}
    if status:
        flt["status"] = status
    if project_type:
        flt["project_type"] = project_type
    if search:
        rx = {"$regex": re.escape(search.strip()), "$options": "i"}
        flt["$or"] = [{"name": rx}, {"idea": rx}, {"domain": rx}]
    key = {"name": ("name", 1), "created": ("created_at", -1)}.get(sort, ("updated_at", -1))
    return await with_progress(db, await Projects(db).find(flt, sort=[key]))


async def create(db, user_id: str, data: dict) -> dict:
    limit = (await PlatformSettings(db).get_all()).get("max_projects_per_user", 50)
    if await Projects(db).count({"owner_id": user_id}) >= limit:
        raise HTTPException(409, f"Project limit reached ({limit}). Delete a project or ask an administrator to raise the limit.")
    return await Projects(db).insert({**data, "owner_id": user_id})


async def update(db, project: dict, fields: dict) -> dict:
    fields = {k: v for k, v in fields.items() if v is not None}
    return await Projects(db).update(project["id"], fields) if fields else project


async def touch(db, project: dict, in_progress: bool = True) -> None:
    fields = {}
    if in_progress and project.get("status") == "draft":
        fields["status"] = "in_progress"
    await Projects(db).update(project["id"], fields)


async def delete(db, project: dict) -> None:
    for name in PROJECT_COLLECTIONS:
        await db[name].delete_many({"project_id": project["id"]})
    await Projects(db).delete(project["id"])


async def duplicate(db, project: dict, user_id: str) -> dict:
    new = await create(db, user_id, {k: project[k] for k in ("idea", "description", "project_type", "domain", "target_users")} | {"name": f"{project['name']} (copy)"[:120], "status": "draft"})
    reqs = Requirements(db)
    for r in await reqs.find({"project_id": project["id"]}):
        await reqs.insert({**{k: v for k, v in r.items() if k not in ("_id", "id")}, "project_id": new["id"], "id": new_id(), "created_at": utcnow(), "updated_at": utcnow()})
    for c in await Clarifications(db).find({"project_id": project["id"]}):
        await Clarifications(db).insert({**{k: v for k, v in c.items() if k not in ("_id", "id")}, "project_id": new["id"], "id": new_id()})
    for a in await Artifacts(db).find({"project_id": project["id"]}):
        await artifact_service.save(db, new, a["type"], a["data"], "duplicate", f"Copied from '{project['name']}'", validate=False)
    return new

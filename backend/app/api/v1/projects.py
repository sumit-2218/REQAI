from fastapi import APIRouter, Depends, Query

from app.api.deps import current_user, get_db, owned_project
from app.repositories import Activity, Requirements
from app.schemas.api import ProjectIn, ProjectOut, ProjectUpdateIn
from app.schemas.common import Ok
from app.services import project_service

router = APIRouter(tags=["projects"])


@router.get("/projects", response_model=list[ProjectOut])
async def list_projects(search: str | None = None, status: str | None = None, project_type: str | None = None, sort: str = Query("updated", pattern="^(updated|created|name)$"),
                        user: dict = Depends(current_user), db=Depends(get_db)):
    return await project_service.list_projects(db, user["id"], search, status, project_type, sort)


@router.post("/projects", response_model=ProjectOut, status_code=201)
async def create_project(body: ProjectIn, user: dict = Depends(current_user), db=Depends(get_db)):
    p = await project_service.create(db, user["id"], body.model_dump())
    return {**p, "progress": 0}


@router.get("/projects/{project_id}", response_model=ProjectOut)
async def get_project(project: dict = Depends(owned_project), db=Depends(get_db)):
    return (await project_service.with_progress(db, [project]))[0]


@router.patch("/projects/{project_id}", response_model=ProjectOut)
async def update_project(body: ProjectUpdateIn, project: dict = Depends(owned_project), db=Depends(get_db)):
    p = await project_service.update(db, project, body.model_dump())
    return (await project_service.with_progress(db, [p]))[0]


@router.delete("/projects/{project_id}", response_model=Ok)
async def delete_project(project: dict = Depends(owned_project), db=Depends(get_db)):
    await project_service.delete(db, project)
    return Ok()


@router.post("/projects/{project_id}/duplicate", response_model=ProjectOut, status_code=201)
async def duplicate_project(project: dict = Depends(owned_project), user: dict = Depends(current_user), db=Depends(get_db)):
    p = await project_service.duplicate(db, project, user["id"])
    return (await project_service.with_progress(db, [p]))[0]


@router.get("/projects/{project_id}/summary")
async def project_summary(project: dict = Depends(owned_project), db=Depends(get_db)):
    return (await project_service.progress_map(db, [project["id"]]))[project["id"]]


@router.get("/dashboard")
async def dashboard(user: dict = Depends(current_user), db=Depends(get_db)):
    projects = await project_service.with_progress(db, await project_service.list_projects(db, user["id"], None, None, None, "updated"))
    ids = [p["id"] for p in projects]
    reqs = await Requirements(db).find({"project_id": {"$in": ids}}) if ids else []
    approved = sum(1 for r in reqs if r["status"] == "approved")
    status_counts: dict[str, int] = {}
    for p in projects:
        status_counts[p["status"]] = status_counts.get(p["status"], 0) + 1
    activity = await Activity(db).find({"user_id": user["id"]}, sort=[("created_at", -1)], limit=8)
    return {"total_projects": len(projects), "status_counts": status_counts, "recent_projects": projects[:5],
            "requirements": {"total": len(reqs), "approved": approved, "completion_percent": round(100 * approved / len(reqs)) if reqs else 0},
            "average_progress": round(sum(p["progress"] for p in projects) / len(projects)) if projects else 0,
            "recent_activity": [{"id": a["id"], "kind": a["kind"], "message": a["message"], "project_id": a["project_id"], "project_name": a["project_name"], "created_at": a["created_at"]} for a in activity]}

from fastapi import APIRouter, Depends, Request

from app.api.deps import current_user, get_db, owned_project
from app.repositories import Jobs
from app.schemas.api import GenerateIn, JobOut
from app.services import generation_service

router = APIRouter(prefix="/projects/{project_id}", tags=["generation"])


@router.post("/generate/{task}", response_model=JobOut, status_code=202)
async def generate(task: str, request: Request, body: GenerateIn | None = None, project: dict = Depends(owned_project), user: dict = Depends(current_user)):
    opts = (body or GenerateIn()).model_dump()
    return await generation_service.start(request.app.state, project, user, task, opts)


@router.get("/jobs", response_model=list[JobOut])
async def list_jobs(project: dict = Depends(owned_project), db=Depends(get_db)):
    return await Jobs(db).find({"project_id": project["id"]}, sort=[("created_at", -1)], limit=30)


@router.get("/jobs/{job_id}", response_model=JobOut)
async def get_job(job_id: str, project: dict = Depends(owned_project), db=Depends(get_db)):
    return await generation_service.get_job(db, project["id"], job_id)

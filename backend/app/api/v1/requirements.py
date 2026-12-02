from fastapi import APIRouter, Depends

from app.api.deps import current_user, get_db, get_orch, owned_project
from app.schemas.api import (BulkStatusIn, RefineIn, RequirementChangeOut, RequirementCreateIn, RequirementOut, RequirementsOut, RequirementUpdateIn)
from app.schemas.common import Ok
from app.services import context_service, requirement_service

router = APIRouter(prefix="/projects/{project_id}/requirements", tags=["requirements"])


@router.get("", response_model=RequirementsOut)
async def list_requirements(project: dict = Depends(owned_project), db=Depends(get_db)):
    return await requirement_service.grouped(db, project["id"])


@router.post("", response_model=RequirementOut, status_code=201)
async def create_requirement(body: RequirementCreateIn, project: dict = Depends(owned_project), db=Depends(get_db)):
    return await requirement_service.create(db, project, body.model_dump())


@router.get("/changes", response_model=list[RequirementChangeOut])
async def requirement_changes(project: dict = Depends(owned_project), db=Depends(get_db)):
    return await requirement_service.changes(db, project["id"])


@router.post("/bulk-status")
async def bulk_status(body: BulkStatusIn, project: dict = Depends(owned_project), db=Depends(get_db)):
    return {"updated": await requirement_service.bulk_status(db, project, body.status, body.ids)}


@router.patch("/{rid}", response_model=RequirementOut)
async def update_requirement(rid: str, body: RequirementUpdateIn, project: dict = Depends(owned_project), db=Depends(get_db)):
    return await requirement_service.update(db, project, rid, body.model_dump())


@router.delete("/{rid}", response_model=Ok)
async def delete_requirement(rid: str, project: dict = Depends(owned_project), db=Depends(get_db)):
    await requirement_service.delete(db, project, rid)
    return Ok()


@router.post("/{rid}/refine")
async def refine_requirement(rid: str, body: RefineIn, project: dict = Depends(owned_project), user: dict = Depends(current_user), db=Depends(get_db), orch=Depends(get_orch)):
    ctx = await context_service.build_context(db, project)
    return await requirement_service.refine(db, orch, ctx, project, user["id"], rid, body.instruction)

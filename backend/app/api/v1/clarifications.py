from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_db, owned_project
from app.repositories import Clarifications, utcnow
from app.schemas.api import ClarificationAnswerIn, ClarificationOut
from app.schemas.common import Ok

router = APIRouter(prefix="/projects/{project_id}/clarifications", tags=["clarifications"])


@router.get("", response_model=list[ClarificationOut])
async def list_clarifications(project: dict = Depends(owned_project), db=Depends(get_db)):
    return await Clarifications(db).find({"project_id": project["id"]}, sort=[("created_at", 1)])


@router.patch("/{cid}", response_model=ClarificationOut)
async def answer(cid: str, body: ClarificationAnswerIn, project: dict = Depends(owned_project), db=Depends(get_db)):
    repo = Clarifications(db)
    if not await repo.get(cid, project_id=project["id"]):
        raise HTTPException(404, "Clarification not found")
    status = body.status or ("answered" if body.answer.strip() else "open")
    return await repo.update(cid, {"answer": body.answer.strip(), "status": status, "answered_at": utcnow() if status == "answered" else None})


@router.delete("/{cid}", response_model=Ok)
async def delete(cid: str, project: dict = Depends(owned_project), db=Depends(get_db)):
    await Clarifications(db).delete(cid, project_id=project["id"])
    return Ok()

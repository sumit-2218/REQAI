from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_db, owned_project
from app.api.v1._artifact import make_router
from app.services import artifact_service, requirement_service
from app.utils import traceability as tr

router = make_router("traceability")  # stored manual / AI-suggested links
matrix_router = APIRouter(prefix="/projects/{project_id}/traceability", tags=["traceability"])


async def _matrix(db, project):
    reqs = await requirement_service.list_all(db, project["id"])
    d = await artifact_service.all_data(db, project["id"])
    m = tr.build_matrix(reqs, d.get("behavior"), d.get("api_design"), d.get("database_design"), d.get("test_cases"), d.get("traceability", {}).get("links", []))
    return reqs, m


@matrix_router.get("")
async def get_matrix(project: dict = Depends(owned_project), db=Depends(get_db)):
    _, m = await _matrix(db, project)
    return m


@matrix_router.get("/impact/{req_id}")
async def change_impact(req_id: str, project: dict = Depends(owned_project), db=Depends(get_db)):
    reqs, m = await _matrix(db, project)
    if not any(r["req_id"] == req_id for r in reqs):
        raise HTTPException(404, "Requirement not found")
    return tr.impact(req_id, reqs, m)

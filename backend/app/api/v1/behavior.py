from fastapi import Depends, HTTPException

from app.api.deps import get_db, owned_project
from app.api.v1._artifact import make_router
from app.services import artifact_service
from app.utils import diagrams

router = make_router("behavior", "system behavior")


async def _model(db, project):
    a = await artifact_service.get(db, project["id"], "behavior")
    if not a:
        raise HTTPException(404, "No behavior model generated yet")
    return a["data"]


@router.get("/diagram")
async def state_diagram(project: dict = Depends(owned_project), db=Depends(get_db)):
    return {"state": diagrams.state_mermaid(await _model(db, project))}


@router.post("/validate")
async def validate_behavior(project: dict = Depends(owned_project), db=Depends(get_db)):
    issues = diagrams.validate_behavior(await _model(db, project))
    return {"valid": not any(i["severity"] == "error" for i in issues), "issues": issues}

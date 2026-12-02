from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_db, owned_project
from app.api.v1._artifact import make_router
from app.services import artifact_service
from app.utils import diagrams

router = make_router("architecture")


@router.get("/diagram")
async def architecture_diagram(project: dict = Depends(owned_project), db=Depends(get_db)):
    a = await artifact_service.get(db, project["id"], "architecture")
    if not a:
        raise HTTPException(404, "No architecture generated yet")
    return {"architecture": diagrams.architecture_mermaid(a["data"]), "deployment": diagrams.deployment_mermaid(a["data"])}

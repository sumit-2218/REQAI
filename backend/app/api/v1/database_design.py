from fastapi import Depends, HTTPException

from app.api.deps import get_db, owned_project
from app.api.v1._artifact import make_router
from app.services import artifact_service
from app.utils import diagrams

router = make_router("database_design", "database design")


@router.get("/diagram")
async def er_diagram(project: dict = Depends(owned_project), db=Depends(get_db)):
    a = await artifact_service.get(db, project["id"], "database_design")
    if not a:
        raise HTTPException(404, "No database design generated yet")
    return {"er": diagrams.er_mermaid(a["data"])}

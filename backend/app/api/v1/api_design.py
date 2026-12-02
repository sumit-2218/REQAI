from fastapi import Depends, HTTPException

from app.api.deps import get_db, owned_project
from app.api.v1._artifact import make_router
from app.services import artifact_service
from app.utils.openapi import build_openapi

router = make_router("api_design", "API design")


@router.get("/openapi")
async def openapi_spec(project: dict = Depends(owned_project), db=Depends(get_db)):
    a = await artifact_service.get(db, project["id"], "api_design")
    if not a:
        raise HTTPException(404, "No API design generated yet")
    return build_openapi(a["data"], project["name"])

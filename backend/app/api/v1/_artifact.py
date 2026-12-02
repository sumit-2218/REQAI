from fastapi import APIRouter, Depends

from app.api.deps import get_db, owned_project
from app.schemas.api import ArtifactOut, ArtifactPutIn
from app.services import artifact_service


def make_router(type_: str, tag: str | None = None) -> APIRouter:
    router = APIRouter(prefix="/projects/{project_id}/artifacts/" + type_, tags=[tag or type_])

    @router.get("", response_model=ArtifactOut)
    async def get_artifact(project: dict = Depends(owned_project), db=Depends(get_db)):
        return await artifact_service.get_view(db, project["id"], type_)

    @router.put("", response_model=ArtifactOut)
    async def put_artifact(body: ArtifactPutIn, project: dict = Depends(owned_project), db=Depends(get_db)):
        await artifact_service.save(db, project, type_, body.data, "user", body.note)
        return await artifact_service.get_view(db, project["id"], type_)

    return router

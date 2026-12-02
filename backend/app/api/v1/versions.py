from fastapi import APIRouter, Depends, Query

from app.api.deps import get_db, owned_project
from app.schemas.api import VersionMetaOut, VersionOut
from app.services import artifact_service

router = APIRouter(prefix="/projects/{project_id}/versions", tags=["versions"])


@router.get("", response_model=list[VersionMetaOut])
async def list_versions(type: str | None = Query(None), project: dict = Depends(owned_project), db=Depends(get_db)):
    return await artifact_service.list_versions(db, project["id"], type)


@router.get("/{vid}", response_model=VersionOut)
async def get_version(vid: str, project: dict = Depends(owned_project), db=Depends(get_db)):
    return await artifact_service.get_version(db, project["id"], vid)


@router.get("/{vid}/compare")
async def compare(vid: str, to: str = Query("current"), project: dict = Depends(owned_project), db=Depends(get_db)):
    return await artifact_service.compare(db, project["id"], vid, to)


@router.post("/{vid}/restore")
async def restore(vid: str, project: dict = Depends(owned_project), db=Depends(get_db)):
    return await artifact_service.restore(db, project, vid)

import json
import re

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from app.api.deps import get_db, owned_project
from app.repositories import Documents
from app.schemas.api import DocumentIn, DocumentMetaOut, DocumentOut
from app.schemas.common import Ok
from app.services import document_service
from app.utils import export

router = APIRouter(prefix="/projects/{project_id}/documents", tags=["documents"])

MEDIA = {"pdf": "application/pdf", "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "md": "text/markdown; charset=utf-8", "json": "application/json"}


@router.get("", response_model=list[DocumentMetaOut])
async def list_documents(project: dict = Depends(owned_project), db=Depends(get_db)):
    return await Documents(db).find({"project_id": project["id"]}, sort=[("created_at", -1)])


@router.post("", response_model=DocumentOut, status_code=201)
async def generate_document(body: DocumentIn, project: dict = Depends(owned_project), db=Depends(get_db)):
    return await document_service.generate(db, project, body.doc_type)


@router.get("/{did}", response_model=DocumentOut)
async def get_document(did: str, project: dict = Depends(owned_project), db=Depends(get_db)):
    d = await Documents(db).get(did, project_id=project["id"])
    if not d:
        raise HTTPException(404, "Document not found")
    return d


@router.get("/{did}/export")
async def export_document(did: str, format: str = Query("md", pattern="^(pdf|docx|md|json)$"), project: dict = Depends(owned_project), db=Depends(get_db)):
    d = await Documents(db).get(did, project_id=project["id"])
    if not d:
        raise HTTPException(404, "Document not found")
    if format == "pdf":
        body = export.to_pdf(d["markdown"], d["title"])
    elif format == "docx":
        body = export.to_docx(d["markdown"])
    elif format == "json":
        body = json.dumps(d["payload"], indent=2, default=str).encode()
    else:
        body = d["markdown"].encode()
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", f"{project['name']}_{d['doc_type']}")[:80]
    return Response(content=body, media_type=MEDIA[format], headers={"Content-Disposition": f'attachment; filename="{name}.{format}"'})


@router.delete("/{did}", response_model=Ok)
async def delete_document(did: str, project: dict = Depends(owned_project), db=Depends(get_db)):
    await Documents(db).delete(did, project_id=project["id"])
    return Ok()

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.api.deps import current_user, get_db, get_orch, owned_project
from app.repositories import Conversations, Decisions, Messages
from app.schemas.api import ConversationIn, ConversationOut, DecisionIn, DecisionOut, MessageIn, MessageOut
from app.schemas.common import Ok
from app.services import chat_service

router = APIRouter(prefix="/projects/{project_id}", tags=["chat"])


@router.get("/conversations", response_model=list[ConversationOut])
async def list_conversations(project: dict = Depends(owned_project), db=Depends(get_db)):
    return await Conversations(db).find({"project_id": project["id"]}, sort=[("updated_at", -1)])


@router.post("/conversations", response_model=ConversationOut, status_code=201)
async def create_conversation(body: ConversationIn, project: dict = Depends(owned_project), db=Depends(get_db)):
    return await Conversations(db).insert({"project_id": project["id"], "title": body.title})


@router.patch("/conversations/{cid}", response_model=ConversationOut)
async def rename_conversation(cid: str, body: ConversationIn, project: dict = Depends(owned_project), db=Depends(get_db)):
    await chat_service.get_conversation(db, project["id"], cid)
    return await Conversations(db).update(cid, {"title": body.title})


@router.delete("/conversations/{cid}", response_model=Ok)
async def delete_conversation(cid: str, project: dict = Depends(owned_project), db=Depends(get_db)):
    await chat_service.get_conversation(db, project["id"], cid)
    await Messages(db).delete_many({"conversation_id": cid})
    await Conversations(db).delete(cid)
    return Ok()


@router.get("/conversations/{cid}/messages", response_model=list[MessageOut])
async def list_messages(cid: str, project: dict = Depends(owned_project), db=Depends(get_db)):
    await chat_service.get_conversation(db, project["id"], cid)
    return await Messages(db).find({"conversation_id": cid}, sort=[("created_at", 1)])


@router.post("/conversations/{cid}/messages", response_model=MessageOut)
async def send_message(cid: str, body: MessageIn, project: dict = Depends(owned_project), user: dict = Depends(current_user), db=Depends(get_db), orch=Depends(get_orch)):
    return await chat_service.send(db, orch, project, user["id"], cid, body.content)


@router.post("/conversations/{cid}/stream")
async def stream_message(cid: str, body: MessageIn, project: dict = Depends(owned_project), user: dict = Depends(current_user), db=Depends(get_db), orch=Depends(get_orch)):
    await chat_service.get_conversation(db, project["id"], cid)
    return StreamingResponse(chat_service.stream(db, orch, project, user["id"], cid, body.content), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.delete("/conversations/{cid}/messages/{mid}", response_model=Ok)
async def delete_message(cid: str, mid: str, project: dict = Depends(owned_project), db=Depends(get_db)):
    await chat_service.get_conversation(db, project["id"], cid)
    await Messages(db).delete(mid, conversation_id=cid)
    return Ok()


@router.get("/decisions", response_model=list[DecisionOut])
async def list_decisions(project: dict = Depends(owned_project), db=Depends(get_db)):
    return await Decisions(db).find({"project_id": project["id"]}, sort=[("created_at", -1)])


@router.post("/decisions", response_model=DecisionOut, status_code=201)
async def add_decision(body: DecisionIn, project: dict = Depends(owned_project), db=Depends(get_db)):
    return await chat_service.add_decision(db, project, body.text, body.source_message_id)


@router.delete("/decisions/{did}", response_model=Ok)
async def delete_decision(did: str, project: dict = Depends(owned_project), db=Depends(get_db)):
    await Decisions(db).delete(did, project_id=project["id"])
    return Ok()

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import current_user, get_db
from app.repositories import Tickets, new_id, utcnow
from app.schemas.api import TicketIn, TicketMessageIn, TicketOut, TicketUpdateIn

router = APIRouter(prefix="/support", tags=["support"])


async def _load(db, tid: str, user: dict) -> dict:
    t = await Tickets(db).get(tid)
    if not t or (t["user_id"] != user["id"] and user["role"] != "admin"):
        raise HTTPException(404, "Ticket not found")
    return t


@router.post("/tickets", response_model=TicketOut, status_code=201)
async def create_ticket(body: TicketIn, user: dict = Depends(current_user), db=Depends(get_db)):
    return await Tickets(db).insert({"user_id": user["id"], "user_name": user["name"], "subject": body.subject, "description": body.description, "category": body.category, "status": "open", "messages": []})


@router.get("/tickets", response_model=list[TicketOut])
async def list_tickets(all: bool = False, user: dict = Depends(current_user), db=Depends(get_db)):
    flt = {} if (all and user["role"] == "admin") else {"user_id": user["id"]}
    return await Tickets(db).find(flt, sort=[("updated_at", -1)])


@router.get("/tickets/{tid}", response_model=TicketOut)
async def get_ticket(tid: str, user: dict = Depends(current_user), db=Depends(get_db)):
    return await _load(db, tid, user)


@router.post("/tickets/{tid}/messages", response_model=TicketOut)
async def reply(tid: str, body: TicketMessageIn, user: dict = Depends(current_user), db=Depends(get_db)):
    t = await _load(db, tid, user)
    if t["status"] == "closed":
        raise HTTPException(409, "This ticket is closed")
    msg = {"id": new_id(), "author_id": user["id"], "author_name": user["name"], "is_staff": user["role"] == "admin", "content": body.content, "created_at": utcnow()}
    status = t["status"]
    if user["role"] == "admin" and status == "open":
        status = "in_progress"
    elif user["role"] != "admin" and status == "resolved":
        status = "open"
    return await Tickets(db).update(tid, {"messages": [*t["messages"], msg], "status": status})


@router.patch("/tickets/{tid}", response_model=TicketOut)
async def update_status(tid: str, body: TicketUpdateIn, user: dict = Depends(current_user), db=Depends(get_db)):
    t = await _load(db, tid, user)
    if user["role"] != "admin" and body.status != "closed":
        raise HTTPException(403, "You can only close your own tickets")
    return await Tickets(db).update(t["id"], {"status": body.status})

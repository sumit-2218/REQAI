import json
import logging
from collections.abc import AsyncIterator

from fastapi import HTTPException

from app.ai import prompt_service
from app.ai.ai_types import AIError, GenStats
from app.repositories import Conversations, Decisions, Messages, utcnow
from app.services import context_service, usage_service

log = logging.getLogger(__name__)


async def get_conversation(db, project_id: str, cid: str) -> dict:
    c = await Conversations(db).get(cid, project_id=project_id)
    if not c:
        raise HTTPException(404, "Conversation not found")
    return c


async def _prepare(db, project: dict, user_id: str, cid: str, content: str):
    conv = await get_conversation(db, project["id"], cid)
    msgs = Messages(db)
    history = await msgs.find({"conversation_id": cid}, sort=[("created_at", 1)])
    user_msg = await msgs.insert({"conversation_id": cid, "project_id": project["id"], "role": "user", "content": content, "meta": {}})
    if conv["title"] == "New conversation":
        await Conversations(db).update(cid, {"title": content.strip().split("\n")[0][:60]})
    ctx = await context_service.build_context(db, project, query=content, conversation_id=cid)
    messages = prompt_service.chat_messages(ctx, history, content)
    return user_msg, messages


async def _save_reply(db, project: dict, user_id: str, cid: str, text: str, stats: GenStats, orch) -> dict:
    reply = await Messages(db).insert({"conversation_id": cid, "project_id": project["id"], "role": "assistant", "content": text.strip() or "(empty response)",
                                       "meta": {"latency_s": stats.latency_s, "completion_tokens": stats.completion_tokens, "prompt_tokens": stats.prompt_tokens, "model": orch.provider.model_label}})
    await Conversations(db).update(cid, {})
    await usage_service.record_chat(db, orch, user_id, project["id"], stats, True)
    await usage_service.log_activity(db, user_id, project, "chat", "Chatted with AI about the project")
    return reply


async def send(db, orch, project: dict, user_id: str, cid: str, content: str) -> dict:
    _, messages = await _prepare(db, project, user_id, cid, content)
    try:
        res = await orch.chat(messages)
    except AIError as exc:
        await usage_service.record_chat(db, orch, user_id, project["id"], GenStats(), False, str(exc))
        raise HTTPException(503, str(exc))
    return await _save_reply(db, project, user_id, cid, res.text, GenStats(res.prompt_tokens, res.completion_tokens, res.latency_s, res.finish_reason), orch)


def _sse(obj: dict) -> str:
    return f"data: {json.dumps(obj, default=str)}\n\n"


async def stream(db, orch, project: dict, user_id: str, cid: str, content: str) -> AsyncIterator[str]:
    user_msg, messages = await _prepare(db, project, user_id, cid, content)
    yield _sse({"type": "user_message", "message": _public(user_msg)})
    stats = GenStats()
    parts: list[str] = []
    try:
        async for chunk in orch.chat_stream(messages, stats):
            parts.append(chunk)
            yield _sse({"type": "token", "text": chunk})
        reply = await _save_reply(db, project, user_id, cid, "".join(parts), stats, orch)
        yield _sse({"type": "done", "message": _public(reply)})
    except AIError as exc:
        await usage_service.record_chat(db, orch, user_id, project["id"], stats, False, str(exc))
        yield _sse({"type": "error", "message": str(exc)})
    except Exception:  # noqa: BLE001
        log.exception("Chat stream failed")
        await usage_service.log_error(db, "chat_stream", "Unexpected streaming error", user_id)
        yield _sse({"type": "error", "message": "The AI response failed unexpectedly."})


def _public(m: dict) -> dict:
    return {"id": m["id"], "conversation_id": m["conversation_id"], "role": m["role"], "content": m["content"], "created_at": m["created_at"], "meta": m.get("meta", {})}


async def add_decision(db, project: dict, text: str, source_message_id: str | None) -> dict:
    if source_message_id and not await Messages(db).get(source_message_id, project_id=project["id"]):
        raise HTTPException(404, "Message not found")
    return await Decisions(db).insert({"project_id": project["id"], "text": text.strip(), "source_message_id": source_message_id})

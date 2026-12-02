import logging

from pymongo import AsyncMongoClient

from app.core.config import Settings

log = logging.getLogger(__name__)

INDEXES: dict[str, list[tuple[list[tuple[str, int]], dict]]] = {
    "users": [([("email", 1)], {"unique": True})],
    "projects": [([("owner_id", 1), ("updated_at", -1)], {})],
    "conversations": [([("project_id", 1), ("updated_at", -1)], {})],
    "messages": [([("conversation_id", 1), ("created_at", 1)], {}), ([("project_id", 1)], {})],
    "decisions": [([("project_id", 1)], {})],
    "requirements": [([("project_id", 1), ("req_id", 1)], {})],
    "requirement_changes": [([("project_id", 1), ("created_at", -1)], {})],
    "clarifications": [([("project_id", 1), ("created_at", 1)], {})],
    "artifacts": [([("project_id", 1), ("type", 1)], {"unique": True})],
    "artifact_versions": [([("project_id", 1), ("type", 1), ("version", -1)], {})],
    "documents": [([("project_id", 1), ("created_at", -1)], {})],
    "jobs": [([("project_id", 1), ("created_at", -1)], {})],
    "support_tickets": [([("user_id", 1), ("updated_at", -1)], {})],
    "refresh_tokens": [([("jti", 1)], {"unique": True}), ([("expires_at", 1)], {"expireAfterSeconds": 0})],
    "password_resets": [([("token_hash", 1)], {"unique": True}), ([("expires_at", 1)], {"expireAfterSeconds": 0})],
    "ai_usage": [([("created_at", -1)], {})],
    "activity": [([("user_id", 1), ("created_at", -1)], {})],
    "error_logs": [([("created_at", -1)], {})],
}


def create_client(settings: Settings) -> AsyncMongoClient:
    return AsyncMongoClient(settings.mongodb_uri, tz_aware=True, serverSelectionTimeoutMS=5000)


async def init_indexes(db) -> None:
    for name, specs in INDEXES.items():
        for keys, opts in specs:
            try:
                await db[name].create_index(keys, **opts)
            except Exception as exc:  # index conflicts must not stop startup
                log.warning("Index creation failed for %s %s: %s", name, keys, exc)

import uuid
from datetime import datetime, timezone
from typing import Any


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_id() -> str:
    return uuid.uuid4().hex


class Repository:
    """Thin data-access layer. Documents use a string `_id` that is mirrored in `id` for API serialization."""

    name = ""

    def __init__(self, db):
        self.col = db[self.name]

    async def insert(self, doc: dict[str, Any]) -> dict[str, Any]:
        doc = dict(doc)
        doc.setdefault("id", new_id())
        doc["_id"] = doc["id"]
        now = utcnow()
        doc.setdefault("created_at", now)
        doc.setdefault("updated_at", now)
        await self.col.insert_one(doc)
        return doc

    async def get(self, id: str, **flt) -> dict | None:
        return await self.col.find_one({"_id": id, **flt})

    async def one(self, flt: dict) -> dict | None:
        return await self.col.find_one(flt)

    async def find(self, flt: dict | None = None, sort: list[tuple[str, int]] | None = None, limit: int = 0, skip: int = 0) -> list[dict]:
        cur = self.col.find(flt or {})
        if sort:
            cur = cur.sort(sort)
        if skip:
            cur = cur.skip(skip)
        if limit:
            cur = cur.limit(limit)
        return await cur.to_list(length=None)

    async def update(self, id: str, fields: dict[str, Any], **flt) -> dict | None:
        fields = {**fields, "updated_at": utcnow()}
        res = await self.col.update_one({"_id": id, **flt}, {"$set": fields})
        if res.matched_count == 0:
            return None
        return await self.get(id)

    async def delete(self, id: str, **flt) -> bool:
        res = await self.col.delete_one({"_id": id, **flt})
        return res.deleted_count > 0

    async def delete_many(self, flt: dict) -> int:
        res = await self.col.delete_many(flt)
        return res.deleted_count

    async def count(self, flt: dict | None = None) -> int:
        return await self.col.count_documents(flt or {})

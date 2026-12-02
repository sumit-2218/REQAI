"""Minimal in-memory async stand-in for a PyMongo AsyncDatabase (only the operations the app uses). For tests only."""
import copy
import re
from types import SimpleNamespace


def _get(doc, key):
    return doc.get(key)


def _match(doc, flt) -> bool:
    for k, cond in flt.items():
        if k == "$or":
            if not any(_match(doc, c) for c in cond):
                return False
            continue
        val = _get(doc, k)
        if isinstance(cond, dict) and any(x.startswith("$") for x in cond):
            for op, arg in cond.items():
                if op == "$in" and val not in arg:
                    return False
                if op == "$nin" and val in arg:
                    return False
                if op == "$ne" and val == arg:
                    return False
                if op == "$gt" and not (val is not None and val > arg):
                    return False
                if op == "$gte" and not (val is not None and val >= arg):
                    return False
                if op == "$lt" and not (val is not None and val < arg):
                    return False
                if op == "$regex" and not re.search(arg, str(val or ""), re.I if "i" in cond.get("$options", "") else 0):
                    return False
        elif isinstance(val, list) and not isinstance(cond, list):
            if cond not in val:
                return False
        elif val != cond:
            return False
    return True


class FakeCursor:
    def __init__(self, docs):
        self.docs = docs

    def sort(self, key, direction=None):
        specs = key if isinstance(key, list) else [(key, direction)]
        for k, d in reversed(specs):
            self.docs.sort(key=lambda x, k=k: (x.get(k) is None, x.get(k)), reverse=d == -1)
        return self

    def skip(self, n):
        self.docs = self.docs[n:]
        return self

    def limit(self, n):
        self.docs = self.docs[:n] if n else self.docs
        return self

    async def to_list(self, length=None):
        return self.docs[:length] if length else self.docs


class FakeCollection:
    def __init__(self):
        self.docs: list[dict] = []

    async def insert_one(self, doc):
        self.docs.append(copy.deepcopy(doc))
        return SimpleNamespace(inserted_id=doc.get("_id"))

    async def find_one(self, flt=None):
        for d in self.docs:
            if _match(d, flt or {}):
                return copy.deepcopy(d)
        return None

    def find(self, flt=None):
        return FakeCursor([copy.deepcopy(d) for d in self.docs if _match(d, flt or {})])

    async def update_one(self, flt, update):
        for d in self.docs:
            if _match(d, flt):
                for k, v in update.get("$set", {}).items():
                    d[k] = copy.deepcopy(v)
                for k, v in update.get("$inc", {}).items():
                    d[k] = d.get(k, 0) + v
                for k, v in update.get("$push", {}).items():
                    d.setdefault(k, []).append(copy.deepcopy(v))
                return SimpleNamespace(matched_count=1, modified_count=1)
        return SimpleNamespace(matched_count=0, modified_count=0)

    async def delete_one(self, flt):
        for i, d in enumerate(self.docs):
            if _match(d, flt):
                del self.docs[i]
                return SimpleNamespace(deleted_count=1)
        return SimpleNamespace(deleted_count=0)

    async def delete_many(self, flt):
        keep = [d for d in self.docs if not _match(d, flt)]
        n = len(self.docs) - len(keep)
        self.docs = keep
        return SimpleNamespace(deleted_count=n)

    async def count_documents(self, flt=None):
        return sum(1 for d in self.docs if _match(d, flt or {}))

    async def create_index(self, *a, **k):
        return None


class FakeDB:
    def __init__(self):
        self._c: dict[str, FakeCollection] = {}

    def __getitem__(self, name):
        return self._c.setdefault(name, FakeCollection())

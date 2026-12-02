"""Structural JSON diff used for version comparison."""
from typing import Any

KEYS = ("req_id", "id", "name", "path", "question")


def _key_for(items: list) -> str | None:
    if not items or not all(isinstance(i, dict) for i in items):
        return None
    for k in KEYS:
        vals = [i.get(k) for i in items]
        if all(v not in (None, "") for v in vals) and len(set(map(str, vals))) == len(vals):
            return k
    return None


def diff_json(a: Any, b: Any, path: str = "") -> list[dict]:
    out: list[dict] = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k in ("updated_at", "created_at", "id", "project_id", "_id"):
                continue
            p = f"{path}.{k}" if path else k
            if k not in a:
                out.append({"path": p, "op": "added", "before": None, "after": b[k]})
            elif k not in b:
                out.append({"path": p, "op": "removed", "before": a[k], "after": None})
            else:
                out += diff_json(a[k], b[k], p)
    elif isinstance(a, list) and isinstance(b, list):
        ka, kb = _key_for(a), _key_for(b)
        if ka and ka == kb:
            ma, mb = {str(i[ka]): i for i in a}, {str(i[kb]): i for i in b}
            for k in list(ma) + [x for x in mb if x not in ma]:
                p = f"{path}[{k}]"
                if k not in mb:
                    out.append({"path": p, "op": "removed", "before": ma[k], "after": None})
                elif k not in ma:
                    out.append({"path": p, "op": "added", "before": None, "after": mb[k]})
                else:
                    out += diff_json(ma[k], mb[k], p)
        elif a != b:
            out.append({"path": path, "op": "changed", "before": a, "after": b})
    elif a != b:
        out.append({"path": path, "op": "changed", "before": a, "after": b})
    return out

import re

_STOP = set("the a an and or of to in for with on by is are be as at from that this it will can must should user users system able allow when then than into per via".split())


def tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", (text or "").lower()) if t not in _STOP and len(t) > 2]


def best_requirement(text: str, reqs: list[dict]) -> str | None:
    """Lexical fallback used when the model fails to reference a valid requirement ID."""
    q = set(tokens(text))
    best, score = None, 0
    for r in reqs:
        s = len(q & set(tokens(r["title"] + " " + r.get("description", ""))))
        if s > score:
            best, score = r["req_id"], s
    return best


def filter_ids(ids, valid: set[str]) -> list[str]:
    out = []
    for i in ids or []:
        i = str(i).strip().upper() if str(i).strip().upper() in valid else str(i).strip()
        if i in valid and i not in out:
            out.append(i)
    return out


def clip(text: str, n: int) -> str:
    text = (text or "").strip()
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"

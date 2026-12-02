"""Stable identifiers for artifact items so traceability links survive edits."""
import re


def _is_blank(v) -> bool:
    return not (v and str(v).strip())


def assign_ids(artifact_type: str, data: dict) -> dict:
    if artifact_type == "behavior":
        used = {t["id"] for t in data.get("transitions", []) if not _is_blank(t.get("id"))}
        n = 0
        for t in data.get("transitions", []):
            if _is_blank(t.get("id")):
                n += 1
                while f"T-{n:03d}" in used:
                    n += 1
                t["id"] = f"T-{n:03d}"
                used.add(t["id"])
        if _is_blank(data.get("initial_state")) and data.get("states"):
            data["initial_state"] = data["states"][0]["name"]
    elif artifact_type == "api_design":
        _fill(data.get("endpoints", []), "API")
    elif artifact_type == "test_cases":
        _fill(data.get("test_cases", []), "TC")
    return data


def _fill(items: list[dict], prefix: str) -> None:
    used = {i["id"] for i in items if not _is_blank(i.get("id"))}
    n = 0
    for it in items:
        if _is_blank(it.get("id")):
            n += 1
            while f"{prefix}-{n:03d}" in used:
                n += 1
            it["id"] = f"{prefix}-{n:03d}"
            used.add(it["id"])


def slug(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_") or "x"

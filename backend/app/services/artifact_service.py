"""Versioned artifacts (tech stack, architecture, DB, API, behavior, tests, trace links) + version history, comparison, restore."""
import re

from fastapi import HTTPException
from pydantic import ValidationError

from app.ai.ai_validator import summarize_errors
from app.repositories import ArtifactVersions, Artifacts, Projects, utcnow
from app.schemas.artifacts import ARTIFACT_SCHEMAS, DOWNSTREAM
from app.utils.artifact_ids import assign_ids
from app.utils.diffing import diff_json
from app.utils.traceability import artifacts_referencing

# which artifacts are affected when an artifact changes (used for "affected artifacts" in version history)
AFFECTS = {"requirements": DOWNSTREAM, "delivery_plan": ["architecture", "tech_stack"], "tech_stack": ["architecture"], "architecture": ["database_design", "api_design"], "database_design": ["api_design", "test_cases"],
           "api_design": ["test_cases"], "behavior": ["test_cases"]}


def check_integrity(type_: str, d: dict) -> list[str]:
    errs: list[str] = []

    def dupes(items, key, label):
        seen = set()
        for i in items:
            v = (i.get(key) or "").strip().lower()
            if v and v in seen:
                errs.append(f"Duplicate {label} '{i.get(key)}'")
            seen.add(v)

    if type_ == "architecture":
        ids = {c["id"] for c in d["components"]}
        dupes(d["components"], "id", "component id")
        for e in d["connections"]:
            if e["source"] not in ids or e["target"] not in ids:
                errs.append(f"Connection {e['source']} -> {e['target']} references an unknown component")
    elif type_ == "database_design":
        names = {e["name"] for e in d["entities"]}
        dupes(d["entities"], "name", "entity name")
        for r in d["relationships"]:
            if r["from_entity"] not in names or r["to_entity"] not in names:
                errs.append(f"Relationship {r['from_entity']} -> {r['to_entity']} references an unknown entity")
    elif type_ == "behavior":
        states = {s["name"] for s in d["states"]}
        dupes(d["states"], "name", "state")
        dupes(d["transitions"], "id", "transition id")
        for t in d["transitions"]:
            for k in ("from_state", "to_state"):
                if t[k] not in states:
                    errs.append(f"Transition {t['id']} references unknown state '{t[k]}'")
        if d.get("initial_state") not in states:
            errs.append(f"Initial state '{d.get('initial_state')}' is not a defined state")
    elif type_ == "api_design":
        dupes(d["endpoints"], "id", "endpoint id")
        seen = set()
        for e in d["endpoints"]:
            k = (e["method"], e["path"])
            if k in seen:
                errs.append(f"Duplicate endpoint {e['method']} {e['path']}")
            seen.add(k)
    elif type_ == "test_cases":
        dupes(d["test_cases"], "id", "test case id")
    return errs


def validate(type_: str, data: dict) -> dict:
    schema = ARTIFACT_SCHEMAS.get(type_)
    if not schema:
        raise HTTPException(404, f"Unknown artifact type '{type_}'")
    try:
        clean = schema.model_validate(data).model_dump()
    except ValidationError as exc:
        raise HTTPException(422, f"Invalid {type_.replace('_', ' ')}: {summarize_errors(exc)}")
    clean = assign_ids(type_, clean)
    errs = check_integrity(type_, clean)
    if errs:
        raise HTTPException(422, "; ".join(errs[:4]))
    return clean


async def get(db, project_id: str, type_: str) -> dict | None:
    return await Artifacts(db).by_type(project_id, type_)


async def get_view(db, project_id: str, type_: str) -> dict:
    a = await get(db, project_id, type_)
    if not a:
        return {"type": type_, "data": None, "version": 0, "stale": False, "updated_at": None}
    return {"type": type_, "data": a["data"], "version": a["version"], "stale": a.get("stale", False), "updated_at": a["updated_at"]}


async def all_data(db, project_id: str) -> dict[str, dict]:
    return {a["type"]: a["data"] for a in await Artifacts(db).find({"project_id": project_id})}


async def save(db, project: dict, type_: str, data: dict, source: str, note: str, validate_data: bool = True, validate: bool | None = None) -> dict:
    do_validate = validate_data if validate is None else validate
    clean = validate_fn(type_, data) if do_validate else data
    repo = Artifacts(db)
    existing = await repo.by_type(project["id"], type_)
    version = (existing["version"] if existing else 0) + 1
    if existing:
        art = await repo.update(existing["id"], {"data": clean, "version": version, "stale": False})
    else:
        art = await repo.insert({"project_id": project["id"], "owner_id": project["owner_id"], "type": type_, "data": clean, "version": version, "stale": False})
    await snapshot(db, project["id"], type_, version, clean, source, note)
    if project.get("status") == "draft":
        await Projects(db).update(project["id"], {"status": "in_progress"})
    else:
        await Projects(db).update(project["id"], {})
    return art


validate_fn = validate  # alias so `save(validate=...)` can shadow the name safely


async def snapshot(db, project_id: str, type_: str, version: int, data, source: str, note: str) -> None:
    await ArtifactVersions(db).insert({"project_id": project_id, "type": type_, "version": version, "data": data, "source": source, "note": note})


async def mark_stale(db, project_id: str, types: list[str] = DOWNSTREAM) -> None:
    for a in await Artifacts(db).find({"project_id": project_id, "type": {"$in": types}}):
        if not a.get("stale"):
            await Artifacts(db).update(a["id"], {"stale": True})


# ------------------------------------------------------------------ version history
async def list_versions(db, project_id: str, type_: str | None) -> list[dict]:
    flt = {"project_id": project_id, **({"type": type_} if type_ else {})}
    rows = await ArtifactVersions(db).find(flt, sort=[("created_at", -1)])
    return rows


async def get_version(db, project_id: str, vid: str) -> dict:
    v = await ArtifactVersions(db).get(vid, project_id=project_id)
    if not v:
        raise HTTPException(404, "Version not found")
    return v


async def _current_data(db, project_id: str, type_: str):
    if type_ == "requirements":
        from app.services import requirement_service

        return await requirement_service.snapshot_data(db, project_id)
    a = await get(db, project_id, type_)
    return a["data"] if a else None


async def compare(db, project_id: str, vid: str, other: str) -> dict:
    a = await get_version(db, project_id, vid)
    if other == "current":
        b_data, b_label = await _current_data(db, project_id, a["type"]), "current"
    else:
        b = await get_version(db, project_id, other)
        if b["type"] != a["type"]:
            raise HTTPException(400, "Versions must be of the same artifact type")
        b_data, b_label = b["data"], f"v{b['version']}"
    changes = diff_json(a["data"], b_data)
    affected: list[str] = []
    if changes:
        affected = list(AFFECTS.get(a["type"], []))
        if a["type"] == "requirements":
            ids = {m for c in changes for m in re.findall(r"\[((?:N?FR)-\d+)\]", c["path"])}
            data = await all_data(db, project_id)
            hit = artifacts_referencing(ids, data.get("behavior"), data.get("api_design"), data.get("database_design"), data.get("test_cases"))
            affected = hit or [x for x in affected if x in data]
        else:
            affected = [x for x in affected]
    return {"from": f"v{a['version']}", "to": b_label, "type": a["type"], "changes": changes, "affected": affected}


async def restore(db, project: dict, vid: str) -> dict:
    v = await get_version(db, project["id"], vid)
    if v["type"] == "requirements":
        from app.services import requirement_service

        await requirement_service.restore(db, project, v["data"], v["version"])
        return {"type": "requirements", "restored_from": v["version"]}
    await save(db, project, v["type"], v["data"], "restore", f"Restored version {v['version']}", validate_data=False)
    return {"type": v["type"], "restored_from": v["version"]}

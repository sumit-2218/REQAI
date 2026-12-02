"""Requirements CRUD, approval workflow, AI refinement, change tracking and generation merge rules."""
from fastapi import HTTPException

from app.ai.ai_types import TaskContext
from app.ai.tasks import requirements as req_task
from app.repositories import ArtifactVersions, Artifacts, RequirementChanges, Requirements, utcnow
from app.schemas.artifacts import DOWNSTREAM
from app.services import artifact_service, project_service, usage_service

FIELDS = ("title", "description", "actor", "priority", "category", "acceptance_criteria", "depends_on", "status")


def clean(r: dict) -> dict:
    return {k: r.get(k) for k in ("req_id", "kind", "title", "description", "actor", "priority", "category", "acceptance_criteria", "depends_on", "status", "source")}


def next_req_id(existing: list[dict], kind: str) -> str:
    prefix = "FR" if kind == "functional" else "NFR"
    nums = [int(r["req_id"].split("-")[1]) for r in existing if r["req_id"].startswith(prefix + "-") and r["req_id"].split("-")[1].isdigit()]
    return f"{prefix}-{(max(nums) if nums else 0) + 1:03d}"


async def list_all(db, project_id: str) -> list[dict]:
    rows = await Requirements(db).find({"project_id": project_id}, sort=[("req_id", 1)])
    return sorted(rows, key=lambda r: (r["kind"] != "functional", len(r["req_id"]), r["req_id"]))


async def grouped(db, project_id: str) -> dict:
    rows = await list_all(db, project_id)
    analysis = await artifact_service.get(db, project_id, "requirements_analysis")
    arts = await Artifacts(db).find({"project_id": project_id, "type": {"$in": DOWNSTREAM}})
    return {"analysis": analysis["data"] if analysis else None, "functional": [r for r in rows if r["kind"] == "functional"],
            "non_functional": [r for r in rows if r["kind"] != "functional"], "stale": any(a.get("stale") for a in arts)}


async def snapshot_data(db, project_id: str) -> dict:
    rows = await list_all(db, project_id)
    return {"functional": [clean(r) for r in rows if r["kind"] == "functional"], "non_functional": [clean(r) for r in rows if r["kind"] != "functional"]}


async def _after(db, project: dict, req_id: str, action: str, summary: str, before: dict | None, after: dict | None, note: str, source: str = "user") -> None:
    await RequirementChanges(db).insert({"project_id": project["id"], "req_id": req_id, "action": action, "summary": summary, "before": before, "after": after})
    last = await ArtifactVersions(db).find({"project_id": project["id"], "type": "requirements"}, sort=[("version", -1)], limit=1)
    await artifact_service.snapshot(db, project["id"], "requirements", (last[0]["version"] if last else 0) + 1, await snapshot_data(db, project["id"]), source, note)
    await artifact_service.mark_stale(db, project["id"])
    await project_service.touch(db, project)


async def get_one(db, project_id: str, rid: str) -> dict:
    r = await Requirements(db).get(rid, project_id=project_id)
    if not r:
        raise HTTPException(404, "Requirement not found")
    return r


async def create(db, project: dict, data: dict) -> dict:
    existing = await list_all(db, project["id"])
    rid = next_req_id(existing, data["kind"])
    doc = {"project_id": project["id"], "req_id": rid, "kind": data["kind"], "title": data["title"], "description": data.get("description", ""),
           "actor": data.get("actor", "User") if data["kind"] == "functional" else "", "priority": data.get("priority", "Medium"), "category": data.get("category", "General"),
           "acceptance_criteria": data.get("acceptance_criteria", []), "depends_on": [d for d in data.get("depends_on", []) if any(e["req_id"] == d for e in existing)],
           "status": "draft", "source": "manual"}
    r = await Requirements(db).insert(doc)
    await _after(db, project, rid, "created", f"Added {rid}: {r['title']}", None, clean(r), f"Added {rid}")
    return r


async def update(db, project: dict, rid: str, fields: dict) -> dict:
    r = await get_one(db, project["id"], rid)
    fields = {k: v for k, v in fields.items() if v is not None and k in FIELDS}
    if r["kind"] != "functional":
        fields.pop("actor", None)
    if "depends_on" in fields:
        valid = {e["req_id"] for e in await list_all(db, project["id"])} - {r["req_id"]}
        fields["depends_on"] = [d for d in fields["depends_on"] if d in valid]
    if not fields:
        return r
    before = clean(r)
    new = await Requirements(db).update(rid, fields)
    status_only = set(fields) == {"status"}
    action = "status" if status_only else "updated"
    summary = f"{r['req_id']} marked {fields['status']}" if status_only else f"Edited {r['req_id']} ({', '.join(sorted(fields))})"
    await _after(db, project, r["req_id"], action, summary, before, clean(new), summary)
    return new


async def delete(db, project: dict, rid: str) -> None:
    r = await get_one(db, project["id"], rid)
    await Requirements(db).delete(rid)
    for o in await Requirements(db).find({"project_id": project["id"], "depends_on": r["req_id"]}):
        await Requirements(db).update(o["id"], {"depends_on": [d for d in o["depends_on"] if d != r["req_id"]]})
    await _after(db, project, r["req_id"], "deleted", f"Deleted {r['req_id']}: {r['title']}", clean(r), None, f"Deleted {r['req_id']}")


async def bulk_status(db, project: dict, status: str, ids: list[str] | None) -> int:
    rows = await list_all(db, project["id"])
    targets = [r for r in rows if (r["id"] in ids if ids is not None else r["status"] == "draft")]
    for r in targets:
        await Requirements(db).update(r["id"], {"status": status})
    if targets:
        await _after(db, project, "*", "status", f"{len(targets)} requirement(s) marked {status}", None, None, f"Bulk {status}")
    return len(targets)


async def refine(db, orch, ctx: TaskContext, project: dict, user_id: str, rid: str, instruction: str) -> dict:
    """Returns a proposal; nothing is saved until the user applies it via update()."""
    from app.ai.ai_types import AIError, AIGenerationError

    r = await get_one(db, project["id"], rid)
    try:
        out = await req_task.refine(orch, ctx, clean(r), instruction)
    except AIError as exc:
        await usage_service.record_runs(db, orch, user_id, project["id"], "refine", [], False, str(exc))
        await usage_service.log_error(db, "refine", str(exc), user_id, getattr(exc, "details", ""))
        raise HTTPException(502, str(exc))
    await usage_service.record_runs(db, orch, user_id, project["id"], "refine", out.runs, True)
    await usage_service.log_activity(db, user_id, project, "refine", f"Refined {r['req_id']} with AI")
    proposal = {k: v for k, v in out.data.items() if k in FIELDS}
    if r["kind"] != "functional":
        proposal.pop("actor", None)
    return {"req_id": r["req_id"], "current": clean(r), "proposal": proposal, "status_warning": "This requirement is approved; applying the proposal will move it back to draft." if r["status"] == "approved" else ""}


async def changes(db, project_id: str, limit: int = 100) -> list[dict]:
    return await RequirementChanges(db).find({"project_id": project_id}, sort=[("created_at", -1)], limit=limit)


async def apply_generated(db, project: dict, data: dict, overwrite_approved: bool) -> dict:
    """Merge AI output. Approved (and manually added) requirements survive unless the user explicitly confirmed overwrite."""
    repo = Requirements(db)
    existing = await list_all(db, project["id"])
    keep = [] if overwrite_approved else [r for r in existing if r["status"] == "approved" or r["source"] == "manual"]
    keep_ids = {r["id"] for r in keep}
    for r in existing:
        if r["id"] not in keep_ids:
            await repo.delete(r["id"])
    kept_titles = {(r["kind"] == "functional", r["title"].strip().lower()) for r in keep}
    pool = list(keep)
    added = 0
    for kind, items in (("functional", data["functional"]), ("non_functional", data["non_functional"])):
        for it in items:
            if (kind == "functional", it["title"].strip().lower()) in kept_titles:
                continue
            rid = next_req_id(pool, kind)
            doc = await repo.insert({"project_id": project["id"], "req_id": rid, "kind": kind, "title": it["title"], "description": it.get("description", ""),
                                     "actor": it.get("actor", "User") if kind == "functional" else "", "priority": it.get("priority", "Medium"), "category": it.get("category", "General"),
                                     "acceptance_criteria": it.get("acceptance_criteria", []), "depends_on": [], "status": "draft", "source": "ai"})
            pool.append(doc)
            added += 1
    if data.get("analysis"):
        await artifact_service.save(db, project, "requirements_analysis", data["analysis"], "ai", "Generated analysis")
    note = f"AI generated {added} requirements" + (f", kept {len(keep)} approved/manual" if keep else "")
    await _after(db, project, "*", "generated", note, None, None, note, source="ai")
    return {"added": added, "kept": len(keep)}


async def restore(db, project: dict, data: dict, version: int) -> None:
    repo = Requirements(db)
    await repo.delete_many({"project_id": project["id"]})
    for kind in ("functional", "non_functional"):
        for r in data.get(kind, []):
            await repo.insert({**r, "project_id": project["id"], "kind": kind})
    await _after(db, project, "*", "restored", f"Restored requirements from version {version}", None, None, f"Restored version {version}", source="restore")

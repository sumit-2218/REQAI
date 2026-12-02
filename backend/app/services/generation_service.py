"""Async generation jobs: create -> run in background -> persist validated artifacts -> record metrics."""
import asyncio
import logging

from fastapi import HTTPException

from app.ai.ai_types import AIError, AIGenerationError
from app.ai.tasks import REGISTRY
from app.repositories import Clarifications, Jobs, utcnow
from app.services import artifact_service, context_service, requirement_service, usage_service

log = logging.getLogger(__name__)

TASKS = list(REGISTRY)
LABELS = {"requirements": "Requirements", "clarifications": "Clarification questions", "delivery_plan": "Budget and timeline plan", "tech_stack": "Technology stack", "architecture": "System architecture",
          "database_design": "Database design", "api_design": "API design", "behavior": "System behavior model", "test_cases": "Test cases", "traceability": "Traceability links"}
NEEDS_REQS = {"clarifications", "delivery_plan", "tech_stack", "architecture", "database_design", "api_design", "behavior", "test_cases", "traceability"}
_running: set[asyncio.Task] = set()


async def mark_orphans_failed(db) -> None:
    for status in ("queued", "running"):
        for j in await Jobs(db).find({"status": status}):
            await Jobs(db).update(j["id"], {"status": "failed", "error": "The server restarted before this job finished.", "finished_at": utcnow()})


async def start(app_state, project: dict, user: dict, task: str, options: dict) -> dict:
    db = app_state.db
    if task not in REGISTRY:
        raise HTTPException(404, f"Unknown generation task '{task}'")
    jobs = Jobs(db)
    active = await jobs.one({"project_id": project["id"], "task": task, "status": {"$in": ["queued", "running"]}})
    if active:
        return active
    if task in NEEDS_REQS:
        reqs = await requirement_service.list_all(db, project["id"])
        if not any(r["kind"] == "functional" and r["status"] != "rejected" for r in reqs):
            raise HTTPException(409, "Generate (or add) functional requirements first.")
        if task == "clarifications" and not await artifact_service.get(db, project["id"], "requirements_analysis"):
            raise HTTPException(409, "Generate requirements first so the AI has an analysis to inspect.")
    if task == "traceability":
        data = await artifact_service.all_data(db, project["id"])
        if not any(k in data for k in ("behavior", "api_design", "database_design", "test_cases")):
            raise HTTPException(409, "Generate at least one design artifact (behavior, API, database or tests) before building traceability.")
    job = await jobs.insert({"project_id": project["id"], "owner_id": user["id"], "task": task, "status": "queued", "progress": 0, "message": "Queued", "error": None, "metrics": {}, "finished_at": None})
    t = asyncio.create_task(run_job(app_state, job["id"], project, user["id"], task, options))
    _running.add(t)
    t.add_done_callback(_running.discard)
    return job


async def run_job(app_state, job_id: str, project: dict, user_id: str, task: str, options: dict) -> None:
    db, orch = app_state.db, app_state.orchestrator
    jobs = Jobs(db)
    await jobs.update(job_id, {"status": "running", "message": "Starting"})
    try:
        ctx = await context_service.build_context(db, project, options)
        if task == "requirements":
            ctx.clarifications = [c for c in ctx.clarifications if c.get("answer")] if options.get("use_clarifications", True) else []

        async def progress(pct: int, message: str) -> None:
            await jobs.update(job_id, {"progress": pct, "message": message})

        ctx.progress = progress  # type: ignore[method-assign]
        out = await REGISTRY[task](orch, ctx)
        await progress(92, "Validating and saving")
        summary = await persist(db, project, user_id, task, out.data, options)
        await usage_service.record_runs(db, orch, user_id, project["id"], task, out.runs, True)
        await usage_service.log_activity(db, user_id, project, "generation", f"Generated {LABELS[task].lower()}")
        lat = round(sum(r.latency_s for _, r in out.runs), 1)
        await jobs.update(job_id, {"status": "succeeded", "progress": 100, "message": "Done", "finished_at": utcnow(),
                                   "metrics": {"latency_s": lat, "model_calls": sum(r.attempts for _, r in out.runs), "completion_tokens": sum(r.completion_tokens for _, r in out.runs),
                                               "warnings": out.warnings, **summary}})
    except AIGenerationError as exc:
        log.warning("Job %s (%s) failed validation: %s", job_id, task, exc.details)
        await usage_service.record_runs(db, orch, user_id, project["id"], task, [], False, str(exc))
        await usage_service.log_error(db, f"ai:{task}", str(exc), user_id, exc.details)
        await jobs.update(job_id, {"status": "failed", "error": str(exc), "message": "Failed", "finished_at": utcnow()})
    except AIError as exc:
        await usage_service.log_error(db, f"ai:{task}", str(exc), user_id)
        await jobs.update(job_id, {"status": "failed", "error": str(exc), "message": "Failed", "finished_at": utcnow()})
    except Exception as exc:  # noqa: BLE001 - never leak internals to the client
        log.exception("Job %s crashed", job_id)
        await usage_service.log_error(db, f"job:{task}", f"{type(exc).__name__}: {exc}", user_id)
        await jobs.update(job_id, {"status": "failed", "error": "Unexpected error while generating. The details were logged for the administrator.", "message": "Failed", "finished_at": utcnow()})


async def persist(db, project: dict, user_id: str, task: str, data: dict, options: dict) -> dict:
    if task == "requirements":
        return await requirement_service.apply_generated(db, project, data, bool(options.get("overwrite_approved")))
    if task == "clarifications":
        repo = Clarifications(db)
        for q in data["questions"]:
            await repo.insert({"project_id": project["id"], "question": q["question"], "reason": q.get("reason", ""), "suggested_answers": q.get("suggested_answers", []), "answer": "", "status": "open", "answered_at": None})
        return {"added": len(data["questions"])}
    await artifact_service.save(db, project, task, data, "ai", f"Generated by AI ({LABELS[task]})")
    return {}


async def get_job(db, project_id: str, job_id: str) -> dict:
    j = await Jobs(db).get(job_id, project_id=project_id)
    if not j:
        raise HTTPException(404, "Job not found")
    return j

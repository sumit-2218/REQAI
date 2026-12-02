from app.ai.ai_types import GenStats
from app.repositories import Activity, AiUsage, ErrorLogs


def _mem(orch) -> int | None:
    try:
        return orch.health().get("process_rss_mb")
    except Exception:
        return None


async def record_runs(db, orch, user_id: str, project_id: str | None, task: str, runs, success: bool, error: str | None = None) -> None:
    """One ai_usage record per generation task (aggregating its model calls)."""
    prompt = sum(r.prompt_tokens for _, r in runs)
    comp = sum(r.completion_tokens for _, r in runs)
    lat = round(sum(r.latency_s for _, r in runs), 2)
    await AiUsage(db).insert({"user_id": user_id, "project_id": project_id, "task": task, "provider": orch.provider.name, "model": orch.provider.model_label,
                              "calls": sum(r.attempts for _, r in runs), "latency_s": lat, "prompt_tokens": prompt, "completion_tokens": comp,
                              "tokens_per_s": round(comp / lat, 1) if lat > 0 else None, "success": success, "error": error, "rss_mb": _mem(orch)})


async def record_chat(db, orch, user_id: str, project_id: str, stats: GenStats, success: bool, error: str | None = None) -> None:
    await AiUsage(db).insert({"user_id": user_id, "project_id": project_id, "task": "chat", "provider": orch.provider.name, "model": orch.provider.model_label, "calls": 1,
                              "latency_s": stats.latency_s, "prompt_tokens": stats.prompt_tokens, "completion_tokens": stats.completion_tokens,
                              "tokens_per_s": round(stats.completion_tokens / stats.latency_s, 1) if stats.latency_s > 0 else None, "success": success, "error": error, "rss_mb": _mem(orch)})


async def log_activity(db, user_id: str, project: dict, kind: str, message: str) -> None:
    await Activity(db).insert({"user_id": user_id, "project_id": project["id"], "project_name": project["name"], "kind": kind, "message": message})


async def log_error(db, where: str, error: str, user_id: str | None = None, details: str = "") -> None:
    await ErrorLogs(db).insert({"where": where, "error": error[:500], "details": details[:1000], "user_id": user_id})

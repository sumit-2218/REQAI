"""Assembles AI task context from the database. Everything is scoped to ONE project, so retrieval can never leak other users' data."""
from app.ai import rag
from app.ai.ai_types import TaskContext
from app.repositories import Clarifications, Decisions, Messages
from app.services import artifact_service, requirement_service


async def build_context(db, project: dict, options: dict | None = None, query: str | None = None, conversation_id: str | None = None) -> TaskContext:
    rows = await requirement_service.list_all(db, project["id"])
    data = await artifact_service.all_data(db, project["id"])
    clar = await Clarifications(db).find({"project_id": project["id"]}, sort=[("created_at", 1)])
    decisions = [d["text"] for d in await Decisions(db).find({"project_id": project["id"]}, sort=[("created_at", 1)])]
    ctx = TaskContext(project=project, functional=[r for r in rows if r["kind"] == "functional"], non_functional=[r for r in rows if r["kind"] != "functional"],
                      analysis=data.get("requirements_analysis"), clarifications=clar, decisions=decisions,
                      artifacts={k: v for k, v in data.items() if k != "requirements_analysis"}, options=options or {})
    if query:
        ctx.retrieved = await _retrieve(db, project, ctx, query, conversation_id)
    return ctx


async def _retrieve(db, project: dict, ctx: TaskContext, query: str, conversation_id: str | None) -> list[str]:
    chunks: list[str] = []
    for r in ctx.functional + ctx.non_functional:
        chunks.append(f"{r['req_id']} {r['title']}: {r.get('description', '')} Acceptance: {'; '.join(r.get('acceptance_criteria', []))}")
    if ctx.analysis:
        for key in ("business_rules", "assumptions", "constraints", "dependencies", "ambiguities", "missing_requirements"):
            chunks += [f"{key.replace('_', ' ')}: {x}" for x in ctx.analysis.get(key, [])]
    for c in ctx.clarifications:
        if c.get("answer"):
            chunks.append(f"Clarification: {c['question']} Answer: {c['answer']}")
    ts = ctx.artifacts.get("tech_stack")
    if ts:
        chunks += [f"Tech {c['category']}: {c['technology']} - {c['reason']}" for c in ts["choices"]]
    # older messages of this project's conversations (the recent turns are already in the prompt)
    old = await Messages(db).find({"project_id": project["id"], **({"conversation_id": {"$ne": conversation_id}} if conversation_id else {})}, sort=[("created_at", -1)], limit=60)
    chunks += [m["content"][:400] for m in old if m["role"] == "user" or len(m["content"]) < 600]
    return rag.retrieve(query, chunks, k=4)

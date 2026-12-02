import logging

from app.ai import prompt_service as ps
from app.ai.ai_types import AIGenerationError, TaskContext
from app.ai.tasks.base import TaskOutput, live_all
from app.ai.text import clip
from app.schemas.artifacts import LinkSuggestions
from app.utils.traceability import build_matrix

log = logging.getLogger(__name__)


async def run(orch, ctx: TaskContext) -> TaskOutput:
    """Links are derived deterministically from artifacts; the model is only asked to propose links for gaps (validated, best effort)."""
    a = ctx.artifacts
    reqs = live_all(ctx)
    matrix = build_matrix(reqs, a.get("behavior"), a.get("api_design"), a.get("database_design"), a.get("test_cases"), a.get("traceability", {}).get("links", []))
    gaps = [m for m in matrix["missing"]][:8]
    out = TaskOutput(data={"links": list(a.get("traceability", {}).get("links", []))})
    if not gaps:
        return out
    trans = a.get("behavior", {}).get("transitions", [])
    eps = a.get("api_design", {}).get("endpoints", [])
    ents = a.get("database_design", {}).get("entities", [])
    tcs = a.get("test_cases", {}).get("test_cases", [])
    listing = "Requirements with gaps:\n" + "\n".join(f"{g['req_id']}: {clip(g['title'], 80)} (missing: {', '.join(g['missing'])})" for g in gaps)
    listing += "\nTransitions:\n" + "\n".join(f"{t['id']}: {t['from_state']} --{t['event']}--> {t['to_state']}" for t in trans[:14])
    listing += "\nEndpoints:\n" + "\n".join(f"{e['id']}: {e['method']} {e['path']} {clip(e['summary'], 50)}" for e in eps[:16])
    listing += "\nEntities: " + ", ".join(e["name"] for e in ents[:12])
    listing += "\nTests:\n" + "\n".join(f"{c['id']}: {clip(c['scenario'], 60)}" for c in tcs[:16])
    valid = {"behavior": {t["id"] for t in trans}, "api": {e["id"] for e in eps}, "database": {e["name"] for e in ents}, "test": {c["id"] for c in tcs}}
    req_ids = {g["req_id"] for g in gaps}
    existing = {(x["requirement_id"], x["kind"], x["target"]) for x in out.data["links"]}
    await ctx.progress(20, "Suggesting links for gaps")
    try:
        res = await orch.structured("link_suggestions", LinkSuggestions, lambda i: ps.build("link_suggestions", ctx, i, listing=listing), max_new_tokens=500)
        out.runs.append(("link_suggestions", res))
        for ln in res.data.links:
            d = ln.model_dump()
            key = (d["requirement_id"].upper(), d["kind"], d["target"])
            if key[0] in req_ids and d["target"] in valid[d["kind"]] and key not in existing:
                out.data["links"].append({"requirement_id": key[0], "kind": d["kind"], "target": d["target"], "source": "ai"})
                existing.add(key)
    except AIGenerationError as exc:
        out.warnings.append("Link suggestions skipped: the AI response was invalid.")
        log.warning("link suggestions failed: %s", exc.details)
    return out

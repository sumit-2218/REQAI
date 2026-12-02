from app.ai import prompt_service as ps
from app.ai.ai_types import TaskContext
from app.ai.tasks.base import TaskOutput, fix_req_ids, live_functional
from app.ai.text import filter_ids
from app.schemas.artifacts import ApiDesign
from app.utils.artifact_ids import assign_ids


def make_normalizer(reqs: list[dict], entity_names: list[str], transition_ids: set[str]):
    emap = {n.lower(): n for n in entity_names}

    def normalize(m: ApiDesign) -> ApiDesign:
        d = m.model_dump()
        seen, eps = set(), []
        for e in d["endpoints"]:
            if not e["path"].startswith("/"):
                e["path"] = "/" + e["path"]
            key = (e["method"], e["path"])
            if key in seen:
                continue
            seen.add(key)
            e["id"] = ""
            e["requirement_ids"] = fix_req_ids(e["requirement_ids"], e["summary"] + " " + e["description"] + " " + e["path"], reqs)
            e["entities"] = [emap[x.lower()] for x in e["entities"] if x.lower() in emap]
            e["transition_ids"] = filter_ids(e["transition_ids"], transition_ids)
            if e["success_status"] < 200 or e["success_status"] > 299:
                e["success_status"] = 201 if e["method"] == "POST" else 200
            eps.append(e)
        d["endpoints"] = eps
        d = assign_ids("api_design", d)
        return ApiDesign.model_validate(d)

    return normalize


async def run(orch, ctx: TaskContext) -> TaskOutput:
    await ctx.progress(10, "Designing the API")
    ents = [e["name"] for e in ctx.artifacts.get("database_design", {}).get("entities", [])]
    tids = {t["id"] for t in ctx.artifacts.get("behavior", {}).get("transitions", [])}
    res = await orch.structured("api_design", ApiDesign, lambda i: ps.build("api_design", ctx, i), normalize=make_normalizer(live_functional(ctx), ents, tids))
    return TaskOutput(data=res.data.model_dump(), runs=[("api_design", res)])

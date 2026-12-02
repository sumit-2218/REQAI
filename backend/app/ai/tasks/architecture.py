from app.ai import prompt_service as ps
from app.ai.ai_types import TaskContext
from app.ai.tasks.base import TaskOutput
from app.schemas.artifacts import Architecture
from app.utils.artifact_ids import slug


def normalize(m: Architecture) -> Architecture:
    d = m.model_dump()
    mapping, used, comps = {}, set(), []
    for c in d["components"]:
        cid = slug(c["id"]).lower()
        base, n = cid, 2
        while cid in used:
            cid = f"{base}_{n}"
            n += 1
        used.add(cid)
        mapping[c["id"].lower()] = cid
        mapping[c["name"].lower()] = cid
        mapping[cid] = cid
        c["id"] = cid
        comps.append(c)
    conns = []
    for e in d["connections"]:
        s, t = mapping.get(e["source"].lower()), mapping.get(e["target"].lower())
        if s and t and s != t:
            conns.append({**e, "source": s, "target": t})
    d["components"], d["connections"] = comps, conns
    return Architecture.model_validate(d)


async def run(orch, ctx: TaskContext) -> TaskOutput:
    await ctx.progress(10, "Designing the architecture")
    res = await orch.structured("architecture", Architecture, lambda i: ps.build("architecture", ctx, i), normalize=normalize)
    return TaskOutput(data=res.data.model_dump(), runs=[("architecture", res)])

from app.ai import prompt_service as ps
from app.ai.ai_types import TaskContext
from app.ai.tasks.base import TaskOutput, fix_req_ids, live_functional, unique_name
from app.schemas.artifacts import DatabaseDesign


def make_normalizer(reqs: list[dict]):
    def normalize(m: DatabaseDesign) -> DatabaseDesign:
        d = m.model_dump()
        used: set[str] = set()
        names = {}
        for e in d["entities"]:
            old = e["name"]
            e["name"] = unique_name(old, used)
            names[old.lower()] = e["name"]
            e["requirement_ids"] = fix_req_ids(e["requirement_ids"], e["name"] + " " + e["description"], reqs)
            if not any(f["primary_key"] for f in e["fields"]):
                e["fields"].insert(0, {"name": "_id", "type": "ObjectId", "required": True, "primary_key": True, "unique": True, "description": "Primary key"})
            fnames = set()
            e["fields"] = [f for f in e["fields"] if not (f["name"].lower() in fnames or fnames.add(f["name"].lower()))]
        rels = []
        for r in d["relationships"]:
            a, b = names.get(r["from_entity"].lower()), names.get(r["to_entity"].lower())
            if a and b:
                t = r["type"].lower().replace(" ", "-").replace("_", "-")
                r.update(from_entity=a, to_entity=b, type=t if t in ("one-to-one", "one-to-many", "many-to-one", "many-to-many") else "one-to-many")
                rels.append(r)
        d["relationships"] = rels
        return DatabaseDesign.model_validate(d)

    return normalize


async def run(orch, ctx: TaskContext) -> TaskOutput:
    await ctx.progress(10, "Designing the database")
    res = await orch.structured("database_design", DatabaseDesign, lambda i: ps.build("database_design", ctx, i), normalize=make_normalizer(live_functional(ctx)))
    return TaskOutput(data=res.data.model_dump(), runs=[("database_design", res)])

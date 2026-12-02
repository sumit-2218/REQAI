from app.ai import prompt_service as ps
from app.ai.ai_types import TaskContext
from app.ai.tasks.base import TaskOutput, fix_req_ids, live_functional
from app.schemas.artifacts import BehaviorModel
from app.utils.artifact_ids import assign_ids


def make_normalizer(reqs: list[dict]):
    def normalize(m: BehaviorModel) -> BehaviorModel:
        d = m.model_dump()
        states, seen = [], {}
        for s in d["states"]:
            if s["name"].lower() not in seen:
                seen[s["name"].lower()] = s["name"]
                states.append(s)
        trans = []
        for t in d["transitions"]:
            for k in ("from_state", "to_state"):  # add states referenced only by transitions
                key = t[k].lower()
                if key not in seen:
                    seen[key] = t[k]
                    states.append({"name": t[k], "description": "", "is_final": False})
                t[k] = seen[key]
            t["id"] = ""
            t["requirement_ids"] = fix_req_ids(t["requirement_ids"], f"{t['event']} {t['action']} {t['from_state']} {t['to_state']}", reqs)
            trans.append(t)
        events, ev_seen = [], set()
        for e in d["events"] + [{"name": t["event"], "description": ""} for t in trans]:
            if e["name"].lower() not in ev_seen:
                ev_seen.add(e["name"].lower())
                events.append(e)
        init = seen.get(d["initial_state"].lower()) if d["initial_state"] else None
        d.update(states=states, transitions=trans, events=events, initial_state=init or states[0]["name"])
        if not any(s["is_final"] for s in states):
            targets = {t["to_state"] for t in trans}
            sources = {t["from_state"] for t in trans}
            for s in states:
                if s["name"] in targets and s["name"] not in sources:
                    s["is_final"] = True
        return BehaviorModel.model_validate(assign_ids("behavior", d))

    return normalize


async def run(orch, ctx: TaskContext) -> TaskOutput:
    await ctx.progress(10, "Modeling system behavior")
    res = await orch.structured("behavior", BehaviorModel, lambda i: ps.build("behavior", ctx, i), normalize=make_normalizer(live_functional(ctx)))
    return TaskOutput(data=res.data.model_dump(), runs=[("behavior", res)])

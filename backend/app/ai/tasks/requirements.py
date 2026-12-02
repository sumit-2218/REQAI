from app.ai import prompt_service as ps
from app.ai.ai_types import TaskContext
from app.ai.tasks.base import TaskOutput
from app.schemas.artifacts import FunctionalOut, NonFunctionalOut, RequirementsAnalysis


def _dedupe(model):
    seen, out = set(), []
    for r in model.requirements:
        k = r.title.strip().lower()
        if k and k not in seen:
            seen.add(k)
            out.append(r)
    if not out:
        raise ValueError("no requirements")
    return model.model_copy(update={"requirements": out[:12]})


def _numbered(items: list[dict], prefix: str) -> list[dict]:
    return [{**r, "req_id": f"{prefix}-{i + 1:03d}", "status": "draft"} for i, r in enumerate(items)]


async def run(orch, ctx: TaskContext) -> TaskOutput:
    out = TaskOutput(data={})
    await ctx.progress(5, "Analyzing the idea")
    a = await orch.structured("analysis", RequirementsAnalysis, lambda i: ps.build("analysis", ctx, i), max_new_tokens=900)
    out.runs.append(("analysis", a))
    ctx.analysis = a.data.model_dump()
    await ctx.progress(30, "Writing functional requirements")
    f = await orch.structured("functional", FunctionalOut, lambda i: ps.build("functional", ctx, i), normalize=_dedupe)
    out.runs.append(("functional", f))
    ctx.functional = _numbered([r.model_dump() for r in f.data.requirements], "FR")
    await ctx.progress(65, "Writing non-functional requirements")
    nf = await orch.structured("non_functional", NonFunctionalOut, lambda i: ps.build("non_functional", ctx, i), normalize=_dedupe)
    out.runs.append(("non_functional", nf))
    out.data = {"analysis": ctx.analysis, "functional": [r.model_dump() for r in f.data.requirements], "non_functional": [r.model_dump() for r in nf.data.requirements]}
    return out


async def refine(orch, ctx: TaskContext, requirement: dict, instruction: str) -> TaskOutput:
    kind = requirement["kind"]
    schema = _schema_for(kind)
    res = await orch.structured(f"refine_{kind}", schema, lambda i: ps.build(f"refine_{kind}", ctx, i, requirement=requirement, instruction=instruction), max_new_tokens=500)
    return TaskOutput(data=res.data.model_dump(), runs=[("refine", res)])


def _schema_for(kind: str):
    from app.schemas.artifacts import FunctionalReqIn, NonFunctionalReqIn

    return FunctionalReqIn if kind == "functional" else NonFunctionalReqIn

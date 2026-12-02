from app.ai import prompt_service as ps
from app.ai.ai_types import TaskContext
from app.ai.tasks.base import TaskOutput
from app.schemas.artifacts import TechStack


async def run(orch, ctx: TaskContext) -> TaskOutput:
    def normalize(m: TechStack) -> TechStack:
        seen, out = set(), []
        for c in m.choices:
            k = (c.category.lower(), c.technology.lower())
            if k not in seen:
                seen.add(k)
                out.append(c)
        return m.model_copy(update={"choices": out})

    await ctx.progress(10, "Evaluating technologies")
    res = await orch.structured("tech_stack", TechStack, lambda i: ps.build("tech_stack", ctx, i), normalize=normalize)
    return TaskOutput(data=res.data.model_dump(), runs=[("tech_stack", res)])

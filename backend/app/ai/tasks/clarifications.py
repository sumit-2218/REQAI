from app.ai import prompt_service as ps
from app.ai.ai_types import TaskContext
from app.ai.tasks.base import TaskOutput
from app.ai.text import tokens
from app.schemas.artifacts import ClarificationsOut


async def run(orch, ctx: TaskContext) -> TaskOutput:
    asked = [c["question"] for c in ctx.clarifications]
    ctx.options["asked"] = asked
    asked_tokens = [set(tokens(q)) for q in asked]

    def normalize(m: ClarificationsOut) -> ClarificationsOut:
        fresh = []
        for q in m.questions:
            t = set(tokens(q.question))
            if any(t and len(t & a) / max(1, len(t | a)) > 0.7 for a in asked_tokens):
                continue
            fresh.append(q)
        if not fresh:
            raise ValueError("only repeated questions")
        return m.model_copy(update={"questions": fresh[:6]})

    await ctx.progress(10, "Looking for gaps and ambiguities")
    res = await orch.structured("clarifications", ClarificationsOut, lambda i: ps.build("clarifications", ctx, i), normalize=normalize, max_new_tokens=900)
    return TaskOutput(data=res.data.model_dump(), runs=[("clarifications", res)])

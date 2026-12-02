"""Budget, scope and delivery planning generated from approved project requirements."""
from app.ai import prompt_service as ps
from app.ai.ai_types import TaskContext
from app.ai.tasks.base import TaskOutput
from app.schemas.artifacts import DeliveryPlan, PlanningInput


async def run(orch, ctx: TaskContext) -> TaskOutput:
    inputs = PlanningInput.model_validate(ctx.options.get("planning_input") or {})

    def normalize(plan: DeliveryPlan) -> DeliveryPlan:
        # Owner-entered budget constraints are source-of-truth; never let a model alter them.
        features = plan.features[:12]
        for feature in features:
            feature.phase = feature.phase if feature.phase in {"MVP", "Phase 2", "Later"} else "Later"
            feature.effort_hours = max(0, feature.effort_hours)
            feature.cost_estimate = max(0, feature.cost_estimate)
        return plan.model_copy(update={"inputs": inputs, "features": features, "milestones": plan.milestones[:8], "risks": plan.risks[:8]})

    await ctx.progress(10, "Assessing scope and constraints")
    result = await orch.structured("delivery_plan", DeliveryPlan, lambda i: ps.build("delivery_plan", ctx, i), normalize=normalize, max_new_tokens=1500)
    return TaskOutput(data=result.data.model_dump(), runs=[("delivery_plan", result)])

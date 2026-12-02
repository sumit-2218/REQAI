from app.ai.tasks import api, architecture, behavior, clarifications, database, delivery_plan, requirements, tech_stack, test_cases, traceability

# task name -> async run(orchestrator, TaskContext) -> TaskOutput
REGISTRY = {
    "requirements": requirements.run,
    "clarifications": clarifications.run,
    "tech_stack": tech_stack.run,
    "delivery_plan": delivery_plan.run,
    "architecture": architecture.run,
    "database_design": database.run,
    "api_design": api.run,
    "behavior": behavior.run,
    "test_cases": test_cases.run,
    "traceability": traceability.run,
}

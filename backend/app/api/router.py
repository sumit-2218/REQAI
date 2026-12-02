from fastapi import APIRouter

from app.api.v1 import (admin, ai, api_design, architecture, auth, behavior, chat, clarifications, database_design, delivery_plan, documents, jobs, projects, requirements, support, tech_stack,
                        test_cases, traceability, users, versions)

api_router = APIRouter()
for module in (auth, users, projects, chat, requirements, clarifications, delivery_plan, tech_stack, architecture, database_design, api_design, behavior, test_cases, traceability, jobs, versions,
               documents, support, admin, ai):
    api_router.include_router(module.router)
api_router.include_router(traceability.matrix_router)

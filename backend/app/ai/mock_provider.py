"""Deterministic stand-in provider for automated tests / UI demos WITHOUT a model. It is NOT a language model."""
import asyncio
import json
import re

from app.ai.ai_types import GenParams, GenResult, GenStats


def _ids(text: str) -> list[str]:
    seen: list[str] = []
    for m in re.findall(r"\b(?:FR|NFR)-\d{3}\b", text):
        if m not in seen:
            seen.append(m)
    return seen


def _canned(task: str, prompt: str) -> dict:
    ids = [i for i in _ids(prompt) if i.startswith("FR")] or ["FR-001"]
    if task == "analysis":
        return {"project_overview": "A software system described by the user.", "actors": [{"name": "User", "description": "Primary user"}, {"name": "Administrator", "description": "Manages the platform"}],
                "business_rules": ["Only authenticated users can access data"], "assumptions": ["Users have a modern browser"], "constraints": ["Must run locally"],
                "dependencies": ["Email provider"], "missing_requirements": ["Reporting needs are not described"], "potential_conflicts": [], "ambiguities": ["Expected number of users is unknown"]}
    if task == "functional":
        return {"requirements": [
            {"title": "User registration", "description": "The system shall let visitors register.", "actor": "User", "priority": "High", "category": "Authentication", "acceptance_criteria": ["Given a valid email when registering then an account is created"]},
            {"title": "Create item", "description": "The system shall let users create items.", "actor": "User", "priority": "High", "category": "Core", "acceptance_criteria": ["Given valid input when saving then the item is stored"]},
            {"title": "Search items", "description": "The system shall let users search items.", "actor": "User", "priority": "Medium", "category": "Core", "acceptance_criteria": ["Given a keyword then matching items are listed"]}]}
    if task == "non_functional":
        return {"requirements": [
            {"title": "Response time", "description": "Pages shall load quickly.", "priority": "High", "category": "Performance", "acceptance_criteria": ["95% of requests under 500 ms"]},
            {"title": "Password security", "description": "Passwords shall be hashed.", "priority": "High", "category": "Security", "acceptance_criteria": ["Passwords are never stored in plain text"]}]}
    if task == "clarifications":
        return {"questions": [{"question": "How many users are expected?", "reason": "Drives scalability decisions", "suggested_answers": ["Under 100", "Thousands"]},
                              {"question": "Is multi-language support needed?", "reason": "Affects UI design", "suggested_answers": ["English only", "Multiple"]}]}
    if task == "tech_stack":
        return {"summary": "Simple, local-first stack.", "choices": [
            {"category": "Frontend", "technology": "React", "reason": "Component model", "advantages": ["Ecosystem"], "disadvantages": ["Boilerplate"]},
            {"category": "Backend", "technology": "FastAPI", "reason": "Fast async API", "advantages": ["Typing"], "disadvantages": ["Younger ecosystem"]},
            {"category": "Database", "technology": "MongoDB", "reason": "Flexible documents", "advantages": ["Schema flexibility"], "disadvantages": ["Weaker joins"]}],
            "considerations": [{"factor": "Security", "note": "JWT and hashed passwords"}]}
    if task == "delivery_plan":
        return {"feasibility": "Medium", "executive_summary": "A focused MVP is feasible when scope is controlled.", "delivery_strategy": "Deliver essential workflows first and defer advanced automation.",
                "architecture_recommendation": "Modular monolith", "architecture_reason": "A small team can ship and maintain it faster with lower infrastructure cost.",
                "budget": {"stated_budget": 300000, "estimated_low": 250000, "estimated_high": 420000, "monthly_running_low": 5000, "monthly_running_high": 15000, "budget_gap": 120000, "note": "Development effort plus basic managed infrastructure."},
                "timeline": {"target_weeks": 12, "estimated_low_weeks": 10, "estimated_high_weeks": 16, "buffer_weeks": 2, "on_track": False, "note": "Assumes one full-time developer and part-time testing."},
                "features": [{"feature": "Core user workflow", "requirement_ids": ids[:1], "phase": "MVP", "effort_hours": 80, "cost_estimate": 80000, "rationale": "Delivers the primary user outcome"}, {"feature": "Advanced reporting", "requirement_ids": ids[1:2] or ids[:1], "phase": "Phase 2", "effort_hours": 32, "cost_estimate": 32000, "rationale": "Can follow after core adoption"}],
                "milestones": [{"name": "Scope and design", "duration_weeks": 2, "outcome": "MVP scope and flows approved"}, {"name": "MVP build", "duration_weeks": 6, "outcome": "Core features ready for testing"}, {"name": "Testing and release", "duration_weeks": 2, "outcome": "Production-ready MVP"}],
                "team": [{"role": "Full-stack developer", "allocation": "Full time", "reason": "Builds the core application"}, {"role": "QA tester", "allocation": "Part time", "reason": "Validates critical journeys"}],
                "build_vs_buy": ["Use a managed email provider", "Use a payment gateway instead of processing cards directly"], "risks": [{"risk": "Scope growth", "impact": "High", "mitigation": "Freeze the MVP feature list before development"}], "next_steps": ["Approve MVP features", "Confirm team availability", "Create sprint backlog"]}
    if task == "architecture":
        return {"style": "Layered", "summary": "Web client, API and database.", "components": [
            {"id": "web", "name": "Web App", "type": "frontend", "responsibility": "UI", "technologies": ["React"]},
            {"id": "api", "name": "API", "type": "backend", "responsibility": "Business logic", "technologies": ["FastAPI"]},
            {"id": "db", "name": "Database", "type": "database", "responsibility": "Persistence", "technologies": ["MongoDB"]}],
            "connections": [{"source": "web", "target": "api", "protocol": "HTTPS", "description": "REST calls"}, {"source": "api", "target": "db", "protocol": "TCP", "description": "Queries"}],
            "data_flows": [{"name": "Create item", "steps": ["User submits form", "API validates", "DB stores"]}],
            "deployment_description": "Single host.", "deployment_nodes": [{"name": "App host", "description": "Runs everything", "components": ["web", "api", "db"]}]}
    if task == "database_design":
        return {"database_type": "MongoDB", "entities": [
            {"name": "User", "description": "Account", "requirement_ids": ids[:1], "fields": [{"name": "_id", "type": "ObjectId", "required": True, "primary_key": True, "unique": True}, {"name": "email", "type": "string", "required": True, "unique": True}], "indexes": [{"fields": ["email"], "unique": True, "reason": "login"}], "constraints": ["email unique"]},
            {"name": "Item", "description": "Stored item", "requirement_ids": ids[1:2] or ids[:1], "fields": [{"name": "_id", "type": "ObjectId", "required": True, "primary_key": True}, {"name": "owner_id", "type": "ObjectId", "required": True}], "indexes": [], "constraints": []}],
            "relationships": [{"from_entity": "User", "to_entity": "Item", "type": "one-to-many", "description": "owns", "via_field": "owner_id"}]}
    if task == "api_design":
        return {"title": "Mock API", "version": "1.0.0", "base_path": "/api/v1", "auth_scheme": "Bearer JWT", "endpoints": [
            {"method": "POST", "path": "/auth/register", "summary": "Register", "requirement_ids": ids[:1], "entities": ["User"], "request_body": [{"name": "email", "type": "string", "required": True}], "response_fields": [{"name": "id", "type": "string"}], "success_status": 201, "auth_required": False, "validation_rules": ["valid email"], "error_responses": [{"status": 409, "description": "Exists"}]},
            {"method": "POST", "path": "/items", "summary": "Create item", "requirement_ids": ids[1:2] or ids[:1], "entities": ["Item"], "request_body": [{"name": "title", "type": "string", "required": True}], "response_fields": [{"name": "id", "type": "string"}], "success_status": 201, "validation_rules": [], "error_responses": [{"status": 400, "description": "Invalid"}]}]}
    if task == "behavior":
        return {"name": "Item lifecycle", "initial_state": "Draft", "states": [{"name": "Draft"}, {"name": "Published"}, {"name": "Archived", "is_final": True}], "events": [{"name": "publish"}, {"name": "archive"}],
                "transitions": [{"from_state": "Draft", "event": "publish", "condition": "valid", "action": "store", "to_state": "Published", "requirement_ids": ids[:1]},
                                {"from_state": "Published", "event": "archive", "condition": "", "action": "hide", "to_state": "Archived", "requirement_ids": ids[1:2] or ids[:1]}]}
    if task == "test_cases":
        return {"test_cases": [{"requirement_id": i, "scenario": f"Verify {i}", "preconditions": ["System running"], "steps": ["Perform action"], "expected_results": ["Action succeeds"], "priority": "High", "test_type": "Functional"} for i in ids[:3]]}
    if task == "link_suggestions":
        return {"links": []}
    if task.startswith("refine_"):
        return {"title": "Refined requirement", "description": "The system shall do this in a clearer, testable way.", "actor": "User", "priority": "High", "category": "General", "acceptance_criteria": ["Given X when Y then Z"]}
    return {}


class MockProvider:
    name = "mock"
    model_label = "mock-provider (not a language model)"

    def __init__(self, delay: float = 0.0):
        self.delay = delay

    async def load(self) -> None:
        return None

    def count_tokens(self, text: str) -> int:
        return max(1, len(text) // 4)

    def health(self) -> dict:
        return {"provider": self.name, "model": self.model_label, "loaded": True, "device": "none", "error": None}

    def _reply(self, messages: list[dict]) -> str:
        sysm = messages[0]["content"]
        m = re.search(r"\[\[TASK:(\w+)\]\]", sysm)
        if m:
            return json.dumps(_canned(m.group(1), "\n".join(x["content"] for x in messages[1:])))
        return "This is a mock assistant reply. Set AI_PROVIDER=ollama to use the local Ollama model."

    async def generate(self, messages: list[dict], params: GenParams) -> GenResult:
        if self.delay:
            await asyncio.sleep(self.delay)
        text = self._reply(messages)
        return GenResult(text, sum(self.count_tokens(x["content"]) for x in messages), self.count_tokens(text), 0.01)

    async def stream(self, messages: list[dict], params: GenParams, stats: GenStats):
        text = self._reply(messages)
        for w in text.split(" "):
            await asyncio.sleep(0)
            yield w + " "
        stats.prompt_tokens = sum(self.count_tokens(x["content"]) for x in messages)
        stats.completion_tokens = self.count_tokens(text)
        stats.latency_s = 0.01

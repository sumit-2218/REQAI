import json

import pytest

from app.ai import prompt_service as ps
from app.ai.ai_types import AIGenerationError, GenParams, GenResult, TaskContext
from app.ai.ai_validator import ValidationFailure, parse_and_validate
from app.ai.json_repair import repair_json
from app.ai.orchestrator import AIOrchestrator
from app.ai.rag import retrieve
from app.ai.tasks import behavior, requirements
from app.schemas.artifacts import BehaviorModel, FunctionalOut


class ScriptedProvider:
    """Returns pre-scripted outputs, so retry/repair logic can be tested deterministically."""
    name, model_label = "scripted", "scripted"

    def __init__(self, outputs):
        self.outputs, self.calls = list(outputs), []

    def count_tokens(self, text):
        return len(text) // 4

    async def load(self):
        return None

    def health(self):
        return {"provider": "scripted", "loaded": True}

    async def generate(self, messages, params: GenParams):
        self.calls.append(messages)
        item = self.outputs.pop(0)
        text, reason = item if isinstance(item, tuple) else (item, "stop")
        return GenResult(text, 10, 20, 0.1, reason)


GOOD = json.dumps({"requirements": [{"title": "Login", "description": "d", "actor": "User", "priority": "high", "category": "Auth", "acceptance_criteria": "single string"}]})


def ctx():
    return TaskContext(project={"name": "P", "idea": "idea"})


async def test_retry_after_invalid_then_valid(settings):
    prov = ScriptedProvider(["this is not json at all", GOOD])
    res = await AIOrchestrator(prov, settings).structured("functional", FunctionalOut, lambda i: ps.build("functional", ctx(), i))
    assert res.attempts == 2 and res.repaired
    r = res.data.requirements[0]
    assert r.priority == "High" and r.acceptance_criteria == ["single string"]  # lenient coercion
    assert "not acceptable" in prov.calls[1][-1]["content"]  # repair prompt was sent
    assert len(prov.calls[1]) == len(prov.calls[0]) + 2


async def test_truncated_output_is_repaired_not_trusted(settings):
    cut = '{"requirements":[{"title":"A","description":"x"},{"title":"B","descr'
    res = await AIOrchestrator(ScriptedProvider([(cut, "length")]), settings).structured("functional", FunctionalOut, lambda i: ps.build("functional", ctx(), i))
    assert [r.title for r in res.data.requirements] == ["A", "B"]


async def test_invalid_output_is_never_returned(settings):
    prov = ScriptedProvider(["nope", '{"wrong": 1}', '{"requirements": []}'])
    with pytest.raises(AIGenerationError) as exc:
        await AIOrchestrator(prov, settings).structured("functional", FunctionalOut, lambda i: ps.build("functional", ctx(), i))
    assert exc.value.task == "functional" and "Nothing was saved" in str(exc.value)
    assert "output excerpt" in exc.value.details and "excerpt" not in str(exc.value)  # internals stay out of the user message


async def test_timeout_fails_fast(settings):
    prov = ScriptedProvider([("{", "timeout"), GOOD])
    with pytest.raises(AIGenerationError):
        await AIOrchestrator(prov, settings).structured("functional", FunctionalOut, lambda i: ps.build("functional", ctx(), i))
    assert len(prov.calls) == 1


async def test_retry_asks_for_fewer_items(settings):
    prov = ScriptedProvider(["bad", GOOD])
    await AIOrchestrator(prov, settings).structured("functional", FunctionalOut, lambda i: ps.build("functional", ctx(), i))
    assert "Write 8" in prov.calls[0][1]["content"] and "Write 6" in prov.calls[1][1]["content"]


def test_validator_and_root_list_coercion():
    m, _ = parse_and_validate('[{"title":"x"}]', FunctionalOut)
    assert m.requirements[0].title == "x"
    with pytest.raises(ValidationFailure):
        parse_and_validate('{"requirements":[{"description":"no title"}]}', FunctionalOut)


async def test_behavior_normalizer_repairs_references(settings):
    raw = json.dumps({"states": [{"name": "Draft"}], "initial_state": "draft",
                      "transitions": [{"from_state": "draft", "event": "submit", "to_state": "Review", "action": "notify reviewer", "requirement_ids": ["FR-999"]}]})
    c = ctx()
    c.functional = [{"req_id": "FR-001", "title": "Submit a draft for review", "description": "notify reviewer", "status": "draft"}]
    out = await behavior.run(AIOrchestrator(ScriptedProvider([raw]), settings), c)
    d = out.data
    assert {s["name"] for s in d["states"]} == {"Draft", "Review"}  # missing state added
    t = d["transitions"][0]
    assert t["id"] == "T-001" and t["from_state"] == "Draft" and d["initial_state"] == "Draft"
    assert t["requirement_ids"] == ["FR-001"]  # invalid id replaced by lexical match


async def test_requirements_task_runs_three_calls(settings):
    analysis = json.dumps({"project_overview": "o", "actors": [{"name": "U"}]})
    nf = json.dumps({"requirements": [{"title": "Fast", "priority": "high", "category": "Performance"}]})
    prov = ScriptedProvider([analysis, GOOD, nf])
    out = await requirements.run(AIOrchestrator(prov, settings), ctx())
    assert out.data["analysis"]["project_overview"] == "o" and len(out.data["functional"]) == 1 and len(prov.calls) == 3
    assert "FR-001" in prov.calls[2][1]["content"]  # NFR prompt sees the functional requirements


def test_repair_json_cases():
    assert repair_json('```json\n{"a":1,}\n```').obj == {"a": 1}
    assert repair_json('{"a":[1,2,],"b":True}').obj == {"a": [1, 2], "b": True}
    assert repair_json("").obj is None
    assert repair_json('{"a":{"b":[1,2').obj == {"a": {"b": [1, 2]}}
    assert repair_json('text before {"a": 1} and after').obj == {"a": 1}


def test_prompt_budget_and_rag():
    msgs = [{"role": "system", "content": "s" * 100}] + [{"role": "user", "content": "u" * 400}, {"role": "assistant", "content": "a" * 400}] * 6 + [{"role": "user", "content": "last question"}]
    fitted = ps.fit_to_budget(msgs, lambda t: len(t) // 4, 300)
    assert fitted[0]["role"] == "system" and fitted[-1]["content"] == "last question" and len(fitted) < len(msgs)
    top = retrieve("payment gateway refunds", ["User login with email", "Refunds are processed via the payment gateway", "Dark mode"], k=1)
    assert top == ["Refunds are processed via the payment gateway"]

import logging

from app.ai import prompt_service as ps
from app.ai.ai_types import AIGenerationError, TaskContext
from app.ai.tasks.base import TaskOutput, live_functional
from app.ai.text import filter_ids
from app.schemas.artifacts import TestCases
from app.utils.artifact_ids import assign_ids

log = logging.getLogger(__name__)
BATCH = 3
MAX_REQS = 24


def make_normalizer(batch: list[dict], endpoint_ids: set[str], transition_ids: set[str]):
    valid = {r["req_id"] for r in batch}

    def normalize(m: TestCases) -> TestCases:
        out = []
        for c in m.test_cases:
            d = c.model_dump()
            rid = d["requirement_id"].strip().upper()
            if rid not in valid:
                if len(batch) == 1:
                    rid = batch[0]["req_id"]
                else:
                    continue
            d.update(requirement_id=rid, id="", endpoint_ids=filter_ids(d["endpoint_ids"], endpoint_ids), transition_ids=filter_ids(d["transition_ids"], transition_ids))
            if not d["steps"] or not d["expected_results"]:
                continue
            out.append(d)
        if not out:
            raise ValueError("no usable test cases")
        return TestCases.model_validate({"test_cases": out})

    return normalize


async def run(orch, ctx: TaskContext) -> TaskOutput:
    reqs = live_functional(ctx)[:MAX_REQS]
    if not reqs:
        raise AIGenerationError("There are no functional requirements to generate tests for.", "test_cases")
    eps = {e["id"] for e in ctx.artifacts.get("api_design", {}).get("endpoints", [])}
    trs = {t["id"] for t in ctx.artifacts.get("behavior", {}).get("transitions", [])}
    out = TaskOutput(data={})
    cases: list[dict] = []
    batches = [reqs[i:i + BATCH] for i in range(0, len(reqs), BATCH)]
    failures = 0
    for n, batch in enumerate(batches):
        await ctx.progress(5 + int(85 * n / len(batches)), f"Writing tests ({n + 1}/{len(batches)})")
        try:
            res = await orch.structured("test_cases", TestCases, lambda i, b=batch: ps.build("test_cases", ctx, i, batch=b), normalize=make_normalizer(batch, eps, trs), max_new_tokens=1400)
            out.runs.append(("test_cases", res))
            cases += [c.model_dump() for c in res.data.test_cases]
        except AIGenerationError as exc:
            failures += 1
            out.warnings.append(f"Batch {n + 1} failed: {exc}")
            log.warning("test batch failed: %s", exc.details)
    if not cases:
        raise AIGenerationError("The AI could not produce valid test cases. Nothing was saved; please try again.", "test_cases")
    covered = {c["requirement_id"] for c in cases}
    missing = [r for r in reqs if r["req_id"] not in covered][:BATCH]
    if missing:  # one targeted second pass
        try:
            res = await orch.structured("test_cases", TestCases, lambda i: ps.build("test_cases", ctx, i, batch=missing), normalize=make_normalizer(missing, eps, trs), max_new_tokens=1000)
            out.runs.append(("test_cases", res))
            cases += [c.model_dump() for c in res.data.test_cases]
        except AIGenerationError:
            out.warnings.append("Some requirements still have no test case.")
    out.data = assign_ids("test_cases", {"test_cases": cases})
    return out

from dataclasses import dataclass, field

from app.ai.ai_types import StructuredResult, TaskContext
from app.ai.text import best_requirement, filter_ids


@dataclass
class TaskOutput:
    data: dict
    runs: list[tuple[str, StructuredResult]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def live_functional(ctx: TaskContext) -> list[dict]:
    return [r for r in ctx.functional if r.get("status") != "rejected"]


def live_all(ctx: TaskContext) -> list[dict]:
    return live_functional(ctx) + [r for r in ctx.non_functional if r.get("status") != "rejected"]


def fix_req_ids(ids, text: str, reqs: list[dict]) -> list[str]:
    """Keep only valid requirement IDs; fall back to lexical matching when the model referenced none."""
    valid = {r["req_id"] for r in reqs}
    out = filter_ids(ids, valid)
    if not out:
        b = best_requirement(text, reqs)
        out = [b] if b else []
    return out


def unique_name(name: str, used: set[str]) -> str:
    base, n, cand = name, 2, name
    while cand.lower() in used:
        cand = f"{base} {n}"
        n += 1
    used.add(cand.lower())
    return cand

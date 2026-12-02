"""Builds chat-format message lists from prompt templates and a TaskContext. No model or database code here."""
from collections.abc import Callable

from app.ai import prompts
from app.ai.ai_types import TaskContext
from app.ai.text import clip


def system_prompt(task: str) -> str:
    t = prompts.TASKS[task]
    parts = [f"[[TASK:{task}]]", prompts.BASE, t["instruction"], "JSON format (follow exactly):\n" + t["format"]]
    if t["limits"]:
        parts.append(t["limits"])
    return "\n".join(parts)


def project_block(p: dict, max_chars: int = 1500) -> str:
    lines = [f"Project: {p.get('name', '')}", f"Idea: {clip(p.get('idea', ''), max_chars)}"]
    for label, key in (("Type", "project_type"), ("Domain", "domain"), ("Target users", "target_users")):
        if p.get(key):
            lines.append(f"{label}: {p[key]}")
    if p.get("description"):
        lines.append(f"Description: {clip(p['description'], 600)}")
    return "\n".join(lines)


def requirements_block(reqs: list[dict], max_chars: int = 2200, with_criteria: bool = False) -> str:
    out, used = [], 0
    for r in reqs:
        line = f"{r['req_id']}: {r['title']}"
        if r.get("description"):
            line += f" - {clip(r['description'], 140)}"
        if with_criteria and r.get("acceptance_criteria"):
            line += " | AC: " + clip("; ".join(r["acceptance_criteria"]), 160)
        if used + len(line) > max_chars:
            out.append("...")
            break
        out.append(line)
        used += len(line)
    return "\n".join(out)


def clarification_block(items: list[dict], max_chars: int = 1200) -> str:
    lines = [f"Q: {clip(c['question'], 150)} A: {clip(c['answer'], 200)}" for c in items if c.get("answer")]
    return clip("\n".join(lines), max_chars)


def active_reqs(ctx: TaskContext) -> list[dict]:
    return [r for r in ctx.functional + ctx.non_functional if r.get("status") != "rejected"]


def _decisions(ctx: TaskContext) -> str:
    return ("Decisions made:\n- " + "\n- ".join(clip(d, 200) for d in ctx.decisions[:6])) if ctx.decisions else ""


def build(task: str, ctx: TaskContext, attempt: int = 0, **kw) -> list[dict]:
    """Return messages for a structured task. `attempt` shrinks output size on retries."""
    sysm = system_prompt(task)
    f_reqs = [r for r in ctx.functional if r.get("status") != "rejected"]
    nf_reqs = [r for r in ctx.non_functional if r.get("status") != "rejected"]
    shrink = ("Return at most {n} items.", "Return at most {m} items.", "Return at most {k} items.")
    parts = [project_block(ctx.project)]
    answers = clarification_block(ctx.clarifications)
    if task == "analysis":
        if answers:
            parts.append("Clarifications from the user:\n" + answers)
        parts.append(_decisions(ctx))
    elif task == "functional":
        n = [8, 6, 4][min(attempt, 2)]
        if ctx.analysis:
            parts.append("Actors: " + ", ".join(a["name"] for a in ctx.analysis.get("actors", [])[:6]))
            parts.append("Business rules: " + clip("; ".join(ctx.analysis.get("business_rules", [])), 500))
        if answers:
            parts.append("Clarifications from the user:\n" + answers)
        parts.append(_decisions(ctx))
        parts.append(f"Write {n} functional requirements. Cover the core features first.")
    elif task == "non_functional":
        n = [6, 5, 4][min(attempt, 2)]
        if ctx.analysis:
            parts.append("Constraints: " + clip("; ".join(ctx.analysis.get("constraints", [])), 400))
        parts.append("Functional requirements:\n" + requirements_block(f_reqs, 1200))
        if answers:
            parts.append("Clarifications from the user:\n" + answers)
        parts.append(f"Write {n} non-functional requirements.")
    elif task == "clarifications":
        if ctx.analysis:
            for key, label in (("ambiguities", "Ambiguities"), ("missing_requirements", "Missing"), ("potential_conflicts", "Conflicts")):
                if ctx.analysis.get(key):
                    parts.append(f"{label}: " + clip("; ".join(ctx.analysis[key]), 500))
        parts.append("Requirements:\n" + requirements_block(f_reqs + nf_reqs, 1500))
        asked = ctx.options.get("asked", [])
        if asked:
            parts.append("Already asked (do not repeat):\n- " + "\n- ".join(clip(q, 120) for q in asked[:12]))
        parts.append(f"Write {[5, 4, 3][min(attempt, 2)]} clarification questions.")
    elif task == "tech_stack":
        parts.append("Requirements:\n" + requirements_block(f_reqs + nf_reqs, 2000))
        parts.append(_decisions(ctx))
        parts.append("Preferences/constraints: local-first where possible; keep the stack simple and maintainable.")
    elif task == "delivery_plan":
        parts.append("Requirements (use these IDs in requirement_ids):\n" + requirements_block(f_reqs + nf_reqs, 2400, with_criteria=True))
        inputs = ctx.options.get("planning_input") or {}
        parts.append("Owner delivery constraints (these values are authoritative):\n" + "\n".join(
            f"{key.replace('_', ' ').title()}: {value}" for key, value in inputs.items() if value not in (None, "", [], 0)
        ))
        if ctx.artifacts.get("tech_stack"):
            parts.append("Current technology direction: " + "; ".join(f"{c['category']}: {c['technology']}" for c in ctx.artifacts["tech_stack"]["choices"][:6]))
        parts.append(_decisions(ctx))
    elif task == "architecture":
        parts.append("Requirements:\n" + requirements_block(f_reqs + nf_reqs, 1800))
        ts = ctx.artifacts.get("tech_stack")
        if ts:
            parts.append("Chosen stack: " + "; ".join(f"{c['category']}: {c['technology']}" for c in ts["choices"][:8]))
        parts.append(f"Use at most {[8, 6, 5][min(attempt, 2)]} components.")
    elif task == "database_design":
        parts.append("Requirements (use these IDs in requirement_ids):\n" + requirements_block(f_reqs, 2000))
        ts = ctx.artifacts.get("tech_stack")
        db = next((c["technology"] for c in (ts or {}).get("choices", []) if "database" in c["category"].lower()), "MongoDB")
        parts.append(f"Database technology: {db}")
        parts.append(f"Use at most {[8, 6, 5][min(attempt, 2)]} entities.")
    elif task == "api_design":
        parts.append("Requirements (use these IDs in requirement_ids):\n" + requirements_block(f_reqs, 1600))
        dbd = ctx.artifacts.get("database_design")
        if dbd:
            parts.append("Entities: " + ", ".join(e["name"] for e in dbd["entities"]))
        parts.append(f"Write at most {[14, 10, 7][min(attempt, 2)]} endpoints.")
    elif task == "behavior":
        parts.append("Requirements (use these IDs in requirement_ids):\n" + requirements_block(f_reqs, 1800))
        parts.append(f"Use at most {[8, 6, 5][min(attempt, 2)]} states and {[12, 9, 7][min(attempt, 2)]} transitions.")
    elif task == "test_cases":
        batch = kw["batch"]
        parts.append("Write test cases for ONLY these requirements:\n" + requirements_block(batch, 2400, with_criteria=True))
        parts.append("Allowed requirement IDs: " + ", ".join(r["req_id"] for r in batch))
        parts.append(f"Write at most {[len(batch) * 2, len(batch) * 2 - 1, len(batch)][min(attempt, 2)]} test cases.")
    elif task == "link_suggestions":
        parts.append(kw["listing"])
    elif task.startswith("refine_"):
        r = kw["requirement"]
        parts.append("Requirement:\n" + f"Title: {r['title']}\nDescription: {r.get('description', '')}\nPriority: {r.get('priority')}\nAcceptance criteria: " + "; ".join(r.get("acceptance_criteria", [])))
        parts.append("Instruction: " + kw["instruction"])
    user = "\n\n".join(p for p in parts if p)
    return [{"role": "system", "content": sysm}, {"role": "user", "content": user}]


def repair_messages(messages: list[dict], bad_output: str, problem: str, attempt: int) -> list[dict]:
    shorter = ["use fewer items and shorter strings.", "use the minimum number of items and very short strings."][min(attempt - 1, 1)]
    return messages + [
        {"role": "assistant", "content": clip(bad_output, 700)},
        {"role": "user", "content": prompts.REPAIR.format(problem=clip(problem, 300), shorter=shorter)},
    ]


def chat_messages(ctx: TaskContext, history: list[dict], user_message: str) -> list[dict]:
    reqs = requirements_block(ctx.functional + ctx.non_functional, 1200)
    sysm = prompts.CHAT_SYSTEM + "\n\n" + project_block(ctx.project, 1200)
    if reqs:
        sysm += "\n\nCurrent requirements:\n" + reqs
    if ctx.decisions:
        sysm += "\n\n" + _decisions(ctx)
    if ctx.retrieved:
        sysm += "\n\nRelevant project notes:\n- " + "\n- ".join(clip(r, 300) for r in ctx.retrieved)
    msgs = [{"role": "system", "content": sysm}]
    msgs += [{"role": h["role"], "content": h["content"]} for h in history[-10:] if h["role"] in ("user", "assistant")]
    msgs.append({"role": "user", "content": user_message})
    return msgs


def fit_to_budget(messages: list[dict], count: Callable[[str], int], budget: int) -> list[dict]:
    """Drop the oldest conversation turns, then trim the longest message, until the prompt fits."""
    msgs = [dict(m) for m in messages]

    def total() -> int:
        return sum(count(m["content"]) + 6 for m in msgs)

    guard = 0
    while total() > budget and guard < 200:
        guard += 1
        droppable = [i for i, m in enumerate(msgs) if m["role"] != "system" and i != len(msgs) - 1]
        if droppable and len(msgs) > 2:
            msgs.pop(droppable[0])
            continue
        i = max(range(len(msgs)), key=lambda k: len(msgs[k]["content"]))
        c = msgs[i]["content"]
        if len(c) < 300:
            break
        msgs[i]["content"] = c[: int(len(c) * 0.85)]
    return msgs

"""Real-model smoke test: loads the local Qwen once and checks structured JSON output validates. Run from backend/ with the venv active:
    python ../scripts/smoke_qwen.py
"""
import asyncio
import sys
import time

sys.path.insert(0, ".")
from app.ai import prompt_service as ps  # noqa: E402
from app.ai.ai_types import TaskContext  # noqa: E402
from app.ai.orchestrator import AIOrchestrator  # noqa: E402
from app.ai.qwen_service import QwenProvider  # noqa: E402
from app.ai.tasks import requirements  # noqa: E402
from app.core.config import get_settings  # noqa: E402


async def main() -> None:
    s = get_settings()
    prov = QwenProvider(s)
    t = time.time()
    await prov.load()
    print(f"loaded in {time.time() - t:.1f}s:", prov.health())
    orch = AIOrchestrator(prov, s)
    r = await orch.chat([{"role": "user", "content": "In one sentence, what is a software requirements specification?"}])
    print("chat:", r.text.strip()[:200], f"({r.completion_tokens} tokens, {r.latency_s}s)")
    ctx = TaskContext(project={"name": "Library App", "idea": "A web app for a small library to manage books, members, loans and fines."})
    out = await requirements.run(orch, ctx)
    print("analysis actors:", [a["name"] for a in out.data["analysis"]["actors"]])
    print("functional:", [x["title"] for x in out.data["functional"]])
    print("non-functional:", [x["title"] for x in out.data["non_functional"]])
    print("model calls:", sum(r.attempts for _, r in out.runs), "memory:", prov.manager.memory_info())
    print("OK: structured output validated")


asyncio.run(main())

"""Verify local Ollama chat and a schema-validated REQAI requirements generation.
Run from backend/ with the virtual environment active: python ../scripts/smoke_ollama.py
"""
import asyncio
import sys
import time

sys.path.insert(0, ".")
from app.ai.ai_types import TaskContext  # noqa: E402
from app.ai.orchestrator import AIOrchestrator  # noqa: E402
from app.ai.ollama_service import OllamaProvider  # noqa: E402
from app.ai.tasks import requirements  # noqa: E402
from app.core.config import get_settings  # noqa: E402


async def main() -> None:
    settings = get_settings()
    provider = OllamaProvider(settings)
    started = time.monotonic()
    await provider.load()
    print(f"Ollama ready in {time.monotonic() - started:.1f}s: {provider.health()}")
    orchestrator = AIOrchestrator(provider, settings)
    chat = await orchestrator.chat([{"role": "user", "content": "In one sentence, what is a software requirements specification?"}])
    print("chat:", chat.text.strip()[:240], f"({chat.completion_tokens} tokens, {chat.latency_s}s)")
    context = TaskContext(project={"name": "Library App", "idea": "A small library app to manage books, members, loans and fines."})
    generated = await requirements.run(orchestrator, context)
    print("analysis actors:", [actor["name"] for actor in generated.data["analysis"]["actors"]])
    print("functional requirements:", [item["title"] for item in generated.data["functional"]])
    print("non-functional requirements:", [item["title"] for item in generated.data["non_functional"]])
    print("calls:", sum(result.attempts for _, result in generated.runs))
    print("OK: Ollama chat and structured requirements validated")


asyncio.run(main())

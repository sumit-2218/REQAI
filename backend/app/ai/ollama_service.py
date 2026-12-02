"""Ollama provider for locally served models. Ollama owns model loading and reuses its resident model."""
import asyncio
import json
import logging
import time
from collections.abc import AsyncIterator

import httpx

from app.ai.ai_types import AIError, GenParams, GenResult, GenStats, ModelUnavailableError
from app.core.config import Settings

log = logging.getLogger(__name__)


class OllamaProvider:
    name = "ollama"

    def __init__(self, settings: Settings):
        self.settings = settings
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.model_label = settings.ollama_model
        self._lock = asyncio.Lock()
        self._loaded = False
        self._error: str | None = None

    async def load(self) -> None:
        """Check local Ollama and the configured model; this does not download model weights."""
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()
            models = response.json().get("models", [])
            names = {m.get("name") for m in models} | {m.get("model") for m in models}
            if self.settings.ollama_model not in names:
                raise ModelUnavailableError(
                    f"Ollama model '{self.settings.ollama_model}' is not installed. Run: ollama pull {self.settings.ollama_model}"
                )
            self._loaded, self._error = True, None
        except ModelUnavailableError as exc:
            self._error = str(exc)
            raise
        except Exception as exc:
            self._error = f"Ollama is unavailable at {self.base_url}: {type(exc).__name__}"
            raise ModelUnavailableError(
                "Ollama is not reachable. Start the Ollama app or run `ollama serve`, then retry."
            ) from exc

    def count_tokens(self, text: str) -> int:
        # Ollama does not expose a tokenizer endpoint. This conservative estimate is used only for prompt budgeting.
        return max(1, len(text) // 3)

    def health(self) -> dict:
        return {"provider": self.name, "model": self.model_label, "loaded": self._loaded,
                "device": "managed by Ollama", "error": self._error, "base_url": self.base_url}

    def _payload(self, messages: list[dict], params: GenParams, stream: bool) -> dict:
        return {
            "model": self.settings.ollama_model,
            "messages": messages,
            "stream": stream,
            # Qwen3 otherwise spends its output budget in the thinking channel, which breaks JSON extraction.
            "think": False,
            # Structured calls use a JSON response format; the Ollama API handles the opening brace itself.
            **({"format": "json"} if params.prefill else {}),
            "options": {
                "num_ctx": self.settings.ollama_num_ctx,
                "num_predict": params.max_new_tokens,
                "temperature": params.temperature,
                "top_p": params.top_p,
                "repeat_penalty": params.repetition_penalty,
            },
            "keep_alive": "10m",
        }

    async def generate(self, messages: list[dict], params: GenParams) -> GenResult:
        if not self._loaded:
            await self.load()
        t0 = time.monotonic()
        async with self._lock:
            try:
                async with httpx.AsyncClient(timeout=httpx.Timeout(params.timeout, connect=10)) as client:
                    response = await client.post(f"{self.base_url}/api/chat", json=self._payload(messages, params, False))
                    response.raise_for_status()
                body = response.json()
                text = body.get("message", {}).get("content", "")
                if not text.strip():
                    raise ValueError("Ollama returned an empty response")
                prompt_tokens = int(body.get("prompt_eval_count", 0))
                completion_tokens = int(body.get("eval_count", 0))
                reason = "length" if body.get("done_reason") == "length" else "stop"
                return GenResult(text, prompt_tokens or self.count_tokens(json.dumps(messages)),
                                 completion_tokens or self.count_tokens(text), round(time.monotonic() - t0, 2), reason)
            except httpx.TimeoutException as exc:
                return GenResult("", latency_s=round(time.monotonic() - t0, 2), finish_reason="timeout")
            except Exception as exc:
                raise AIError("Ollama failed while generating a response.") from exc

    async def stream(self, messages: list[dict], params: GenParams, stats: GenStats) -> AsyncIterator[str]:
        if not self._loaded:
            await self.load()
        t0 = time.monotonic()
        pieces: list[str] = []
        async with self._lock:
            try:
                timeout = httpx.Timeout(params.timeout, connect=10)
                async with httpx.AsyncClient(timeout=timeout) as client:
                    async with client.stream("POST", f"{self.base_url}/api/chat", json=self._payload(messages, params, True)) as response:
                        response.raise_for_status()
                        async for line in response.aiter_lines():
                            if not line:
                                continue
                            item = json.loads(line)
                            content = item.get("message", {}).get("content", "")
                            if content:
                                pieces.append(content)
                                yield content
                            if item.get("done"):
                                stats.prompt_tokens = int(item.get("prompt_eval_count", 0)) or self.count_tokens(json.dumps(messages))
                                stats.completion_tokens = int(item.get("eval_count", 0)) or self.count_tokens("".join(pieces))
                                stats.finish_reason = "stop"
            except httpx.TimeoutException as exc:
                stats.finish_reason = "timeout"
                raise AIError("Ollama took too long to stream a response.") from exc
            except Exception as exc:
                stats.finish_reason = "error"
                raise AIError("Ollama failed while streaming a response.") from exc
            finally:
                stats.latency_s = round(time.monotonic() - t0, 2)

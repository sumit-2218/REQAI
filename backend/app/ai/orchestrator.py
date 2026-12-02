"""Provider-independent AI orchestration: token budgeting, structured generation, validation, repair/retry, usage stats."""
import logging
import time
from collections.abc import AsyncIterator, Callable

from app.ai import prompt_service
from app.ai.ai_types import AIGenerationError, GenParams, GenResult, GenStats, LLMProvider, StructuredResult, T
from app.ai.ai_validator import ValidationFailure, parse_and_validate
from app.core.config import Settings

log = logging.getLogger(__name__)


class AIOrchestrator:
    def __init__(self, provider: LLMProvider, settings: Settings):
        self.provider = provider
        self.settings = settings
        self.overrides: dict = {}  # runtime tuning from admin settings (max tokens / temperature)

    def _opt(self, key: str):
        return self.overrides.get(key, getattr(self.settings, key))

    def _fit(self, messages: list[dict]) -> list[dict]:
        return prompt_service.fit_to_budget(messages, self.provider.count_tokens, self.settings.ai_max_prompt_tokens)

    def health(self) -> dict:
        return self.provider.health()

    async def startup(self) -> None:
        await self.provider.load()

    # ------------------------------------------------------------------ chat
    def _chat_params(self) -> GenParams:
        return GenParams(max_new_tokens=int(self._opt("ai_max_new_tokens_chat")), temperature=float(self._opt("ai_temperature_chat")),
                         timeout=self.settings.ai_timeout_seconds)

    async def chat(self, messages: list[dict]) -> GenResult:
        return await self.provider.generate(self._fit(messages), self._chat_params())

    def chat_stream(self, messages: list[dict], stats: GenStats) -> AsyncIterator[str]:
        return self.provider.stream(self._fit(messages), self._chat_params(), stats)

    # ------------------------------------------------------------------ structured generation
    async def structured(self, task: str, schema: type[T], build: Callable[[int], list[dict]], *, normalize: Callable[[T], T] | None = None,
                         max_new_tokens: int | None = None) -> StructuredResult:
        """build(attempt) -> messages. Retries with a repair prompt and smaller output; invalid output is never returned."""
        params = GenParams(max_new_tokens=max_new_tokens or int(self._opt("ai_max_new_tokens_json")), temperature=float(self._opt("ai_temperature_json")),
                           prefill="{", timeout=self.settings.ai_timeout_seconds)
        total_attempts = 1 + max(0, self.settings.ai_max_retries)
        agg = StructuredResult(data=None, attempts=0)
        problem, last_raw = "", ""
        t0 = time.time()
        for attempt in range(total_attempts):
            messages = build(attempt)
            if attempt > 0:
                messages = prompt_service.repair_messages(messages, last_raw, problem, attempt)
            res = await self.provider.generate(self._fit(messages), params)
            agg.attempts += 1
            agg.prompt_tokens += res.prompt_tokens
            agg.completion_tokens += res.completion_tokens
            last_raw = res.text
            if res.finish_reason == "timeout":
                raise AIGenerationError("The AI model took too long to respond. Try again or reduce the project size.", task, "timeout")
            try:
                model, repaired = parse_and_validate(res.text, schema, res.finish_reason)
                if normalize:
                    model = normalize(model)
                agg.data, agg.repaired = model, repaired or attempt > 0
                agg.latency_s = round(time.time() - t0, 2)
                return agg
            except ValidationFailure as exc:
                problem = ("the JSON was cut off (too long)" if exc.truncated else "the JSON was invalid") + f": {exc}"
                log.warning("AI task %s attempt %d failed validation: %s", task, attempt + 1, problem)
            except ValueError as exc:  # raised by normalizers on semantically empty results
                problem = f"the content was unusable: {exc}"
                log.warning("AI task %s attempt %d rejected: %s", task, attempt + 1, problem)
        raise AIGenerationError(f"The AI could not produce a valid {task.replace('_', ' ')} after {total_attempts} attempts. Nothing was saved; please try again.",
                                task, f"{problem} | output excerpt: {last_raw[:300]!r}")

"""Qwen provider: runs generation in worker threads, one request at a time (single model, 8 GB RAM), with timeout + cancellation."""
import asyncio
import logging
import threading
import time
from collections.abc import AsyncIterator

from app.ai.ai_types import AIError, GenParams, GenResult, GenStats, ModelUnavailableError
from app.ai.model_manager import ModelManager
from app.core.config import Settings

log = logging.getLogger(__name__)


class QwenProvider:
    name = "qwen"

    def __init__(self, settings: Settings):
        self.settings = settings
        self.manager = ModelManager(settings)
        self._lock = asyncio.Lock()
        self.model_label = settings.qwen_model_id + (" + LoRA" if settings.qwen_lora_adapter_path else "")

    async def load(self) -> None:
        if not self.manager.loaded:
            await asyncio.to_thread(self.manager.load)

    def count_tokens(self, text: str) -> int:
        tok = self.manager.tokenizer
        return len(tok.encode(text)) if tok is not None else max(1, len(text) // 3)

    def health(self) -> dict:
        m = self.manager
        return {"provider": self.name, "model": self.model_label, "loaded": m.loaded, "device": m.device if m.loaded else None,
                "dtype": m.dtype_name or None, "load_seconds": m.load_seconds or None, "error": m.error, "adapter": m.adapter or None, **m.memory_info()}

    # ------------------------------------------------------------------ internals
    def _inputs(self, messages: list[dict], params: GenParams):
        tok = self.manager.tokenizer
        text = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        if params.prefill:
            text += params.prefill
        return tok(text, return_tensors="pt").to(self.manager.device)

    def _gen_kwargs(self, params: GenParams, cancel: threading.Event, deadline: float):
        from transformers import StoppingCriteria, StoppingCriteriaList

        class Stop(StoppingCriteria):
            def __call__(self, input_ids, scores, **kw):  # noqa: ANN001
                import torch

                flag = cancel.is_set() or time.time() > deadline
                return torch.full((input_ids.shape[0],), flag, dtype=torch.bool, device=input_ids.device)

        sample = params.temperature > 0.01
        kw = dict(max_new_tokens=params.max_new_tokens, do_sample=sample, repetition_penalty=params.repetition_penalty,
                  pad_token_id=self.manager.tokenizer.eos_token_id, stopping_criteria=StoppingCriteriaList([Stop()]))
        if sample:
            kw.update(temperature=params.temperature, top_p=params.top_p)
        return kw

    def _generate_sync(self, messages: list[dict], params: GenParams, cancel: threading.Event) -> GenResult:
        import torch

        t0 = time.time()
        deadline = t0 + params.timeout
        for attempt in (0, 1):
            try:
                inputs = self._inputs(messages, params)
                with torch.inference_mode():
                    out = self.manager.model.generate(**inputs, **self._gen_kwargs(params, cancel, deadline))
                break
            except RuntimeError as exc:
                if attempt == 0 and self.manager.device == "mps":
                    log.warning("MPS generation failed (%s); retrying on CPU", exc)
                    self.manager.fallback_to_cpu()
                    continue
                raise AIError("The AI model failed while generating a response.") from exc
        n_in = inputs["input_ids"].shape[1]
        new_ids = out[0][n_in:]
        text = self.manager.tokenizer.decode(new_ids, skip_special_tokens=True)
        n_new = int(new_ids.shape[0])
        eos = self.manager.tokenizer.eos_token_id
        finished = n_new > 0 and int(new_ids[-1]) in {eos, self.manager.tokenizer.convert_tokens_to_ids("<|im_end|>")}
        reason = "stop" if finished or n_new < params.max_new_tokens else "length"
        if time.time() > deadline and not finished:
            reason = "timeout"
        return GenResult((params.prefill or "") + text, n_in, n_new, round(time.time() - t0, 2), reason)

    # ------------------------------------------------------------------ public API
    async def generate(self, messages: list[dict], params: GenParams) -> GenResult:
        if not self.manager.loaded:
            await self.load()
        cancel = threading.Event()
        async with self._lock:
            task = asyncio.create_task(asyncio.to_thread(self._generate_sync, messages, params, cancel))
            try:
                return await asyncio.shield(task)
            except asyncio.CancelledError:
                cancel.set()  # stop generating if the caller went away
                raise

    async def stream(self, messages: list[dict], params: GenParams, stats: GenStats) -> AsyncIterator[str]:
        if not self.manager.loaded:
            await self.load()
        from transformers import TextIteratorStreamer

        loop = asyncio.get_running_loop()
        cancel = threading.Event()
        async with self._lock:
            t0 = time.time()
            inputs = self._inputs(messages, params)
            streamer = TextIteratorStreamer(self.manager.tokenizer, skip_prompt=True, skip_special_tokens=True)
            error: list[BaseException] = []

            def run():
                import torch

                try:
                    with torch.inference_mode():
                        self.manager.model.generate(**inputs, streamer=streamer, **self._gen_kwargs(params, cancel, t0 + params.timeout))
                except BaseException as exc:  # noqa: BLE001
                    error.append(exc)
                    streamer.end()

            th = threading.Thread(target=run, daemon=True)
            th.start()
            it = iter(streamer)
            parts: list[str] = []
            try:
                while True:
                    chunk = await loop.run_in_executor(None, next, it, None)
                    if chunk is None:
                        break
                    parts.append(chunk)
                    yield chunk
            finally:
                cancel.set()
                await loop.run_in_executor(None, th.join, 5)
                stats.prompt_tokens = int(inputs["input_ids"].shape[1])
                stats.completion_tokens = self.count_tokens("".join(parts))
                stats.latency_s = round(time.time() - t0, 2)
                stats.finish_reason = "error" if error else "stop"
            if error:
                raise AIError("The AI model failed while generating a response.") from error[0]


__all__ = ["QwenProvider", "ModelUnavailableError"]

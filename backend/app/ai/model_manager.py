"""Loads the local Qwen model ONCE and keeps it in memory. Never downloads anything (local_files_only)."""
import glob
import logging
import os
import threading
import time
from pathlib import Path

from app.ai.ai_types import ModelUnavailableError
from app.core.config import Settings

log = logging.getLogger(__name__)


def find_local_model(settings: Settings) -> str:
    """Explicit QWEN_MODEL_PATH first, then the Hugging Face cache (where an earlier download lives)."""
    if settings.qwen_model_path:
        p = Path(settings.qwen_model_path).expanduser()
        if (p / "config.json").exists():
            return str(p)
        raise ModelUnavailableError(f"QWEN_MODEL_PATH '{p}' does not contain a model (config.json not found).")
    repo = "models--" + settings.qwen_model_id.replace("/", "--")
    roots = [os.environ.get("HF_HUB_CACHE"), os.path.join(os.environ.get("HF_HOME", ""), "hub") if os.environ.get("HF_HOME") else None,
             os.path.expanduser("~/.cache/huggingface/hub")]
    for root in filter(None, roots):
        snaps = sorted(glob.glob(os.path.join(root, repo, "snapshots", "*")), key=os.path.getmtime, reverse=True)
        for s in snaps:
            if os.path.exists(os.path.join(s, "config.json")):
                return s
    raise ModelUnavailableError(
        f"Local model '{settings.qwen_model_id}' was not found in the Hugging Face cache. "
        "Set QWEN_MODEL_PATH in backend/.env to the folder that contains the model (run scripts/find_qwen.sh to locate it)."
    )


class ModelManager:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._lock = threading.Lock()
        self.model = None
        self.tokenizer = None
        self.device = "cpu"
        self.dtype_name = ""
        self.model_path = ""
        self.load_seconds = 0.0
        self.error: str | None = None
        self.adapter = ""

    @property
    def loaded(self) -> bool:
        return self.model is not None

    def _pick_device(self, torch) -> str:
        want = self.settings.ai_device.lower()
        if want == "cpu":
            return "cpu"
        if want in ("auto", "mps") and torch.backends.mps.is_available():
            return "mps"
        return "cpu"

    def load(self) -> None:
        with self._lock:
            if self.model is not None:
                return
            try:
                import torch
                from transformers import AutoModelForCausalLM, AutoTokenizer

                path = find_local_model(self.settings)
                t0 = time.time()
                self.device = self._pick_device(torch)
                name = self.settings.ai_dtype.lower() or ("float16" if self.device == "mps" else "bfloat16")
                dtype = {"float16": torch.float16, "bfloat16": torch.bfloat16, "float32": torch.float32}.get(name, torch.float16)
                self.dtype_name = name
                log.info("Loading Qwen from %s on %s (%s)", path, self.device, name)
                tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
                model = AutoModelForCausalLM.from_pretrained(path, torch_dtype=dtype, local_files_only=True, low_cpu_mem_usage=True)
                if self.settings.qwen_lora_adapter_path:
                    from peft import PeftModel

                    model = PeftModel.from_pretrained(model, self.settings.qwen_lora_adapter_path, local_files_only=True)
                    self.adapter = self.settings.qwen_lora_adapter_path
                model.to(self.device)
                model.eval()
                self.tokenizer, self.model, self.model_path = tok, model, path
                self.load_seconds = round(time.time() - t0, 1)
                self.error = None
                log.info("Qwen loaded in %.1fs", self.load_seconds)
            except ModelUnavailableError as exc:
                self.error = str(exc)
                raise
            except Exception as exc:  # torch/transformers errors: keep readable, never leak paths to API clients
                self.error = f"Model failed to load: {type(exc).__name__}: {exc}"
                log.exception("Model load failed")
                raise ModelUnavailableError("The local AI model failed to load. Check the server log.") from exc

    def fallback_to_cpu(self) -> None:
        import torch

        if self.device != "cpu" and self.model is not None:
            log.warning("Falling back from %s to CPU", self.device)
            self.model.to("cpu")
            if self.dtype_name == "float16":
                self.model.to(torch.bfloat16)
                self.dtype_name = "bfloat16"
            self.device = "cpu"

    def memory_info(self) -> dict:
        info: dict = {}
        try:
            import psutil

            info["process_rss_mb"] = round(psutil.Process().memory_info().rss / 1e6)
            info["system_available_mb"] = round(psutil.virtual_memory().available / 1e6)
        except Exception:
            pass
        try:
            import torch

            if self.device == "mps" and hasattr(torch, "mps"):
                info["mps_allocated_mb"] = round(torch.mps.current_allocated_memory() / 1e6)
        except Exception:
            pass
        return info

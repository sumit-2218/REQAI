from dataclasses import dataclass, field
from typing import Any, Protocol, TypeVar

T = TypeVar("T")


class AIError(Exception):
    """Base class for AI engine failures (message is safe to show to users)."""


class ModelUnavailableError(AIError):
    pass


class AIGenerationError(AIError):
    def __init__(self, message: str, task: str = "", details: str = ""):
        super().__init__(message)
        self.task = task
        self.details = details  # internal only (admin error log), never returned to users


@dataclass
class GenParams:
    max_new_tokens: int = 512
    temperature: float = 0.2
    top_p: float = 0.9
    repetition_penalty: float = 1.05
    prefill: str | None = None
    timeout: float = 420.0


@dataclass
class GenResult:
    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_s: float = 0.0
    finish_reason: str = "stop"  # stop | length | timeout


@dataclass
class GenStats:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_s: float = 0.0
    finish_reason: str = "stop"


@dataclass
class StructuredResult:
    data: Any
    attempts: int = 1
    repaired: bool = False
    latency_s: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0


class LLMProvider(Protocol):
    name: str
    model_label: str

    def count_tokens(self, text: str) -> int: ...
    async def generate(self, messages: list[dict], params: GenParams) -> GenResult: ...
    def stream(self, messages: list[dict], params: GenParams, stats: GenStats): ...
    async def load(self) -> None: ...
    def health(self) -> dict: ...


@dataclass
class TaskContext:
    project: dict
    functional: list[dict] = field(default_factory=list)
    non_functional: list[dict] = field(default_factory=list)
    analysis: dict | None = None
    clarifications: list[dict] = field(default_factory=list)  # all (answered ones drive generation)
    decisions: list[str] = field(default_factory=list)
    artifacts: dict[str, dict] = field(default_factory=dict)
    retrieved: list[str] = field(default_factory=list)
    options: dict = field(default_factory=dict)

    async def progress(self, pct: int, message: str) -> None:  # replaced by the job runner
        return None

from pydantic import BaseModel, ValidationError

from app.ai.json_repair import repair_json
from app.ai.ai_types import T


class ValidationFailure(Exception):
    def __init__(self, message: str, truncated: bool = False, repaired: bool = False):
        super().__init__(message)
        self.truncated = truncated
        self.repaired = repaired


def _coerce_root(schema: type[BaseModel], obj):
    if isinstance(obj, list) and len(schema.model_fields) == 1:
        return {next(iter(schema.model_fields)): obj}
    return obj


def summarize_errors(exc: ValidationError, limit: int = 5) -> str:
    parts = []
    for e in exc.errors()[:limit]:
        loc = ".".join(str(x) for x in e["loc"])
        parts.append(f"{loc}: {e['msg']}")
    return "; ".join(parts)


def parse_and_validate(raw: str, schema: type[T], finish_reason: str = "stop") -> tuple[T, bool]:
    """Returns (validated model, repaired). Raises ValidationFailure with a message usable in a repair prompt."""
    res = repair_json(raw)
    if res.obj is None:
        raise ValidationFailure(res.error or "No JSON found", truncated=finish_reason == "length" or res.truncated)
    obj = _coerce_root(schema, res.obj)
    if not isinstance(obj, dict):
        raise ValidationFailure("Top-level JSON must be an object", truncated=res.truncated)
    try:
        return schema.model_validate(obj), res.repaired
    except ValidationError as exc:
        raise ValidationFailure(summarize_errors(exc), truncated=res.truncated or finish_reason == "length", repaired=res.repaired) from exc

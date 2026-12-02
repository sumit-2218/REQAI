"""Lenient field types: tolerate the typical sloppiness of small local LLMs while keeping strict stored shapes."""
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field


def flatten(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, dict):
        for k in ("text", "description", "name", "title", "criterion", "value", "question"):
            if isinstance(v.get(k), (str, int, float)):
                return str(v[k]).strip()
        return "; ".join(str(x) for x in v.values() if isinstance(x, (str, int, float)))
    if isinstance(v, list):
        return "; ".join(flatten(x) for x in v)
    return str(v).strip()


def _s(v: Any) -> str:
    return flatten(v)


def _sl(v: Any) -> list[str]:
    if v is None or v == "":
        return []
    if isinstance(v, (str, int, float, dict)):
        t = flatten(v)
        return [t] if t else []
    return [t for t in (flatten(x) for x in v) if t]


def _priority(v: Any) -> str:
    t = flatten(v).lower()
    if t.startswith(("crit", "high", "must", "p0", "p1", "1")):
        return "High"
    if t.startswith(("low", "could", "won", "p3", "3")):
        return "Low"
    return "Medium"


def _method(v: Any) -> str:
    t = flatten(v).upper()
    return t if t in {"GET", "POST", "PUT", "PATCH", "DELETE"} else "GET"


TEST_TYPES = ["Functional", "Integration", "Security", "Performance", "Usability", "Negative", "Acceptance"]


def _test_type(v: Any) -> str:
    t = flatten(v).lower()
    for x in TEST_TYPES:
        if x.lower() in t:
            return x
    return "Functional"


Str = Annotated[str, BeforeValidator(_s)]
NStr = Annotated[str, BeforeValidator(_s), Field(min_length=1)]
StrList = Annotated[list[str], BeforeValidator(_sl)]
Priority = Annotated[Literal["High", "Medium", "Low"], BeforeValidator(_priority)]
HttpMethod = Annotated[Literal["GET", "POST", "PUT", "PATCH", "DELETE"], BeforeValidator(_method)]
TestType = Annotated[str, BeforeValidator(_test_type)]


class Lenient(BaseModel):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True, populate_by_name=True)


class Out(BaseModel):
    """Base for API response models (reads dicts straight from the database)."""
    model_config = ConfigDict(extra="ignore", from_attributes=True)


class Ok(BaseModel):
    ok: bool = True


Timestamp = datetime

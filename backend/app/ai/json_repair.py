"""Extract and safely repair JSON from small-LLM output (code fences, trailing commas, truncation)."""
import json
import re
from dataclasses import dataclass


@dataclass
class RepairResult:
    obj: object | None
    repaired: bool = False
    truncated: bool = False
    error: str = ""


_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.S | re.I)


def _strip(text: str) -> str:
    m = _FENCE.search(text)
    if m:
        text = m.group(1)
    else:
        text = re.sub(r"^```(?:json)?", "", text.strip(), flags=re.I)
    start = min([i for i in (text.find("{"), text.find("[")) if i >= 0], default=-1)
    return text[start:] if start >= 0 else text


def _scan(text: str):
    """Walk the text; return (cut_index_of_balanced_end | None, stack, in_string, last_safe_index)."""
    stack: list[str] = []
    in_str = False
    esc = False
    last_safe = 0  # index just after the last fully completed value/element
    for i, ch in enumerate(text):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
                last_safe = i + 1
            continue
        if ch == '"':
            in_str = True
        elif ch in "{[":
            stack.append("}" if ch == "{" else "]")
        elif ch in "}]":
            if stack:
                stack.pop()
            last_safe = i + 1
            if not stack:
                return i + 1, stack, in_str, last_safe
        elif ch == ",":
            last_safe = i
        elif ch.isdigit() or ch in "elsu":  # numbers / true / false / null tails
            last_safe = i + 1
    return None, stack, in_str, last_safe


def _clean(text: str) -> str:
    text = re.sub(r"\bTrue\b", "true", text)
    text = re.sub(r"\bFalse\b", "false", text)
    text = re.sub(r"\bNone\b", "null", text)
    text = re.sub(r",\s*([}\]])", r"\1", text)  # trailing commas
    text = re.sub(r"//[^\n]*", "", text) if re.search(r'^\s*//', text, re.M) else text
    return text


def repair_json(raw: str) -> RepairResult:
    if not raw or not raw.strip():
        return RepairResult(None, error="Empty response")
    text = _strip(raw.strip())
    try:
        return RepairResult(json.loads(text))
    except json.JSONDecodeError:
        pass
    end, stack, in_str, last_safe = _scan(text)
    if end is not None:  # balanced object followed by junk, or minor syntax problems
        cand = _clean(text[:end])
        try:
            return RepairResult(json.loads(cand), repaired=True)
        except json.JSONDecodeError as exc:
            err = str(exc)
        return RepairResult(None, repaired=True, error=f"Malformed JSON: {err}")
    # Truncated output: cut back to the last completed element, then close open brackets.
    body = text[:last_safe] if last_safe else text
    if in_str and last_safe == 0:
        body = text + '"'
    body = body.rstrip().rstrip(",").rstrip()
    attempts = [
        body,
        re.sub(r',?\s*"[^"\\]*"\s*:\s*$', "", body),  # key whose value was cut off
        re.sub(r',?\s*"[^"\\]*"\s*$', "", body),  # dangling key / string element
        re.sub(r',?\s*"[^"\\]*"\s*:\s*[^,{}\[\]]*$', "", body),  # key with partial scalar value
    ]
    err = ""
    for att in attempts:
        att = att.rstrip().rstrip(",").rstrip()
        _, stack2, _, _ = _scan(att)
        closers = "".join(reversed(stack2))
        for cand in (att + closers, _clean(att + closers)):
            try:
                return RepairResult(json.loads(cand), repaired=True, truncated=True)
            except json.JSONDecodeError as exc:
                err = str(exc)
    return RepairResult(None, repaired=True, truncated=True, error=f"Incomplete JSON could not be repaired: {err}")

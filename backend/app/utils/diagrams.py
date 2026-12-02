"""Deterministic Mermaid generators (rendered by the frontend)."""
import re


def _id(text: str, prefix: str = "n") -> str:
    s = re.sub(r"[^A-Za-z0-9_]", "_", str(text)).strip("_")
    return f"{prefix}_{s}" if s else prefix


def _label(text: str) -> str:
    return str(text).replace('"', "'").replace("\n", " ")[:80]


def architecture_mermaid(arch: dict) -> str:
    lines = ["flowchart LR"]
    comps = arch.get("components", [])
    ids = {c["id"]: _id(c["id"], "c") for c in comps}
    for c in comps:
        lines.append(f'  {ids[c["id"]]}["{_label(c["name"])}<br/><i>{_label(c.get("type", ""))}</i>"]')
    for e in arch.get("connections", []):
        s, t = ids.get(e.get("source")), ids.get(e.get("target"))
        if not s or not t:
            continue
        proto = _label(e.get("protocol", ""))
        lines.append(f'  {s} -->|"{proto}"| {t}' if proto else f"  {s} --> {t}")
    return "\n".join(lines)


def deployment_mermaid(arch: dict) -> str:
    nodes = arch.get("deployment_nodes", [])
    if not nodes:
        return ""
    lines = ["flowchart TB"]
    for i, n in enumerate(nodes):
        body = "<br/>".join(_label(c) for c in n.get("components", [])[:8])
        lines.append(f'  d{i}["<b>{_label(n["name"])}</b><br/>{body}"]')
    for i in range(len(nodes) - 1):
        lines.append(f"  d{i} --- d{i + 1}")
    return "\n".join(lines)


_REL = {"one-to-one": "||--||", "one-to-many": "||--o{", "many-to-one": "}o--||", "many-to-many": "}o--o{"}


def er_mermaid(db: dict) -> str:
    lines = ["erDiagram"]
    names = {e["name"]: _id(e["name"], "E") for e in db.get("entities", [])}
    for e in db.get("entities", []):
        lines.append(f"  {names[e['name']]} {{")
        for f in e.get("fields", []):
            typ = re.sub(r"[^A-Za-z0-9_]", "_", f.get("type") or "string") or "string"
            fname = re.sub(r"[^A-Za-z0-9_]", "_", f["name"]) or "field"
            key = " PK" if f.get("primary_key") else (" UK" if f.get("unique") else "")
            lines.append(f"    {typ} {fname}{key}")
        lines.append("  }")
    for r in db.get("relationships", []):
        a, b = names.get(r["from_entity"]), names.get(r["to_entity"])
        if not a or not b:
            continue
        sym = _REL.get((r.get("type") or "one-to-many").lower().replace(" ", "-"), "||--o{")
        lines.append(f'  {a} {sym} {b} : "{_label(r.get("description") or r.get("via_field") or "has")[:30]}"')
    return "\n".join(lines)


def state_mermaid(model: dict) -> str:
    lines = ["stateDiagram-v2"]
    ids = {s["name"]: _id(s["name"], "S") for s in model.get("states", [])}
    for name, sid in ids.items():
        lines.append(f'  state "{_label(name)}" as {sid}')
    init = model.get("initial_state") or (model["states"][0]["name"] if model.get("states") else "")
    if init in ids:
        lines.append(f"  [*] --> {ids[init]}")
    for s in model.get("states", []):
        if s.get("is_final"):
            lines.append(f"  {ids[s['name']]} --> [*]")
    for t in model.get("transitions", []):
        a, b = ids.get(t["from_state"]), ids.get(t["to_state"])
        if not a or not b:
            continue
        label = _label(t["event"])
        if t.get("condition"):
            label += f" [{_label(t['condition'])[:40]}]"
        if t.get("action"):
            label += f" / {_label(t['action'])[:40]}"
        lines.append(f"  {a} --> {b} : {label.replace(':', ' ')}")
    return "\n".join(lines)


def validate_behavior(model: dict) -> list[dict]:
    """Structural validation of a Current State -> Event -> Condition -> Action -> Next State model."""
    issues: list[dict] = []
    states = {s["name"] for s in model.get("states", [])}
    trans = model.get("transitions", [])
    init = model.get("initial_state")
    if not init:
        issues.append({"severity": "error", "message": "No initial state defined."})
    elif init not in states:
        issues.append({"severity": "error", "message": f"Initial state '{init}' is not a defined state."})
    for t in trans:
        for k in ("from_state", "to_state"):
            if t[k] not in states:
                issues.append({"severity": "error", "message": f"Transition {t.get('id', '')} references unknown state '{t[k]}'."})
        if not t.get("event"):
            issues.append({"severity": "error", "message": f"Transition {t.get('id', '')} has no event."})
        if not t.get("action"):
            issues.append({"severity": "warning", "message": f"Transition {t.get('id', '')} has no action."})
    seen: dict[tuple, str] = {}
    for t in trans:
        key = (t["from_state"], t["event"], (t.get("condition") or "").strip().lower())
        if key in seen and seen[key] != t["to_state"]:
            issues.append({"severity": "error", "message": f"Non-deterministic: state '{t['from_state']}' on '{t['event']}' goes to both '{seen[key]}' and '{t['to_state']}' under the same condition."})
        seen.setdefault(key, t["to_state"])
    reach, frontier = set(), [init] if init in states else []
    while frontier:
        s = frontier.pop()
        if s in reach:
            continue
        reach.add(s)
        frontier += [t["to_state"] for t in trans if t["from_state"] == s]
    if init in states:
        for s in sorted(states - reach):
            issues.append({"severity": "warning", "message": f"State '{s}' is unreachable from the initial state."})
    finals = {s["name"] for s in model.get("states", []) if s.get("is_final")}
    outgoing = {t["from_state"] for t in trans}
    for s in sorted(states - outgoing - finals):
        issues.append({"severity": "warning", "message": f"State '{s}' has no outgoing transitions and is not marked final (dead end)."})
    return issues

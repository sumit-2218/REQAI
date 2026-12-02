"""Requirement -> Behavior -> API -> Database -> Test Case traceability, coverage and change impact."""
from typing import Any

LEVELS = ["behavior", "api", "database", "test"]


def build_matrix(requirements: list[dict], behavior: dict | None, api: dict | None, db: dict | None, tests: dict | None, links: list[dict] | None = None) -> dict[str, Any]:
    links = links or []
    transitions = (behavior or {}).get("transitions", [])
    endpoints = (api or {}).get("endpoints", [])
    entities = (db or {}).get("entities", [])
    cases = (tests or {}).get("test_cases", [])
    reqs = [r for r in requirements if r.get("status") != "rejected"]
    rows = []
    for r in reqs:
        rid = r["req_id"]
        b = {t["id"] for t in transitions if rid in t.get("requirement_ids", [])}
        a = {e["id"] for e in endpoints if rid in e.get("requirement_ids", []) or set(e.get("transition_ids", [])) & b}
        d = {e["name"] for e in entities if rid in e.get("requirement_ids", [])}
        for e in endpoints:
            if e["id"] in a:
                d |= {x for x in e.get("entities", []) if any(en["name"] == x for en in entities)}
        t = {c["id"] for c in cases if c["requirement_id"] == rid}
        for ln in links:
            if ln["requirement_id"] == rid:
                {"behavior": b, "api": a, "database": d, "test": t}[ln["kind"]].add(ln["target"])
        row = {"req_id": rid, "title": r["title"], "kind": r["kind"], "status": r.get("status", "draft"),
               "behaviors": sorted(b), "apis": sorted(a), "entities": sorted(d), "tests": sorted(t)}
        needed = LEVELS if r["kind"] == "functional" else ["test"]
        row["missing"] = [lv for lv in needed if not row[{"behavior": "behaviors", "api": "apis", "database": "entities", "test": "tests"}[lv]]]
        rows.append(row)
    func = [x for x in rows if x["kind"] == "functional"]
    cov = {}
    keymap = {"behavior": "behaviors", "api": "apis", "database": "entities", "test": "tests"}
    for lv in LEVELS:
        base = func if func else rows
        cov[lv] = round(100 * sum(1 for x in base if x[keymap[lv]]) / len(base)) if base else 0
    cov["overall"] = round(sum(cov[lv] for lv in LEVELS) / 4)
    orphans = {
        "transitions": sorted(t["id"] for t in transitions if not t.get("requirement_ids")),
        "endpoints": sorted(e["id"] for e in endpoints if not e.get("requirement_ids") and not e.get("transition_ids")),
        "entities": sorted(e["name"] for e in entities if not e.get("requirement_ids") and not any(e["name"] in ep.get("entities", []) for ep in endpoints)),
        "tests": sorted(c["id"] for c in cases if c["requirement_id"] not in {r["req_id"] for r in reqs}),
    }
    missing = [{"req_id": x["req_id"], "title": x["title"], "missing": x["missing"]} for x in rows if x["missing"]]
    return {"rows": rows, "coverage": cov, "missing": missing, "orphans": orphans}


def impact(req_id: str, requirements: list[dict], matrix: dict) -> dict[str, Any]:
    """Everything touched by changing `req_id`, including transitive dependents (depends_on)."""
    deps: dict[str, set[str]] = {}
    for r in requirements:
        for d in r.get("depends_on", []):
            deps.setdefault(d, set()).add(r["req_id"])
    seen, stack = set(), [req_id]
    while stack:
        x = stack.pop()
        if x in seen:
            continue
        seen.add(x)
        stack += list(deps.get(x, []))
    dependents = sorted(seen - {req_id})
    rows = {r["req_id"]: r for r in matrix["rows"]}
    agg: dict[str, set[str]] = {k: set() for k in ("behaviors", "apis", "entities", "tests")}
    for rid in seen:
        for k in agg:
            agg[k] |= set(rows.get(rid, {}).get(k, []))
    return {"requirement": req_id, "dependent_requirements": dependents, **{k: sorted(v) for k, v in agg.items()}}


def artifacts_referencing(req_ids: set[str], behavior, api, db, tests) -> list[str]:
    out = []
    if behavior and any(set(t.get("requirement_ids", [])) & req_ids for t in behavior.get("transitions", [])):
        out.append("behavior")
    if api and any(set(e.get("requirement_ids", [])) & req_ids for e in api.get("endpoints", [])):
        out.append("api_design")
    if db and any(set(e.get("requirement_ids", [])) & req_ids for e in db.get("entities", [])):
        out.append("database_design")
    if tests and any(c["requirement_id"] in req_ids for c in tests.get("test_cases", [])):
        out.append("test_cases")
    return out

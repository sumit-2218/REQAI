"""Deterministic documentation generation from validated artifacts (no model call, so exports are always consistent with the data)."""
from fastapi import HTTPException

from app.repositories import Clarifications, Documents, utcnow
from app.services import artifact_service, requirement_service
from app.utils import diagrams
from app.utils.openapi import build_openapi
from app.utils.traceability import build_matrix

DOC_TITLES = {"srs": "Software Requirements Specification", "architecture": "System Architecture Document", "database": "Database Design Document",
              "api": "API Documentation", "behavior": "System Behavior Specification", "tests": "Test Documentation"}
NEEDS = {"architecture": "architecture", "database": "database_design", "api": "api_design", "behavior": "behavior", "tests": "test_cases"}


def esc(t) -> str:
    return str(t if t is not None else "").replace("|", "\\|").replace("\n", " ")


def table(headers: list[str], rows: list[list]) -> str:
    if not rows:
        return "_None._\n"
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    out += ["| " + " | ".join(esc(c) for c in r) + " |" for r in rows]
    return "\n".join(out) + "\n"


def bullets(items) -> str:
    return "\n".join(f"- {x}" for x in items) + "\n" if items else "_None._\n"


def _header(project: dict, title: str) -> str:
    return f"# {title}\n\n**Project:** {project['name']}  \n**Generated:** {utcnow().strftime('%Y-%m-%d %H:%M UTC')}  \n**Generator:** REQAI\n\n"


def srs(project, reqs, analysis, data, clarifications) -> str:
    live = [r for r in reqs if r["status"] != "rejected"]
    fr = [r for r in live if r["kind"] == "functional"]
    nfr = [r for r in live if r["kind"] != "functional"]
    md = _header(project, "Software Requirements Specification")
    md += "## 1. Introduction\n\n### 1.1 Purpose\n\n" + (analysis["project_overview"] if analysis else project["idea"]) + "\n\n"
    md += f"### 1.2 Product idea\n\n{project['idea']}\n\n"
    meta = [f"**Type:** {project['project_type']}"] + ([f"**Domain:** {project['domain']}"] if project.get("domain") else []) + ([f"**Target users:** {project['target_users']}"] if project.get("target_users") else [])
    md += "  \n".join(meta) + "\n\n"
    md += "## 2. Overall Description\n\n"
    if analysis:
        md += "### 2.1 Actors\n\n" + table(["Actor", "Description"], [[a["name"], a["description"]] for a in analysis["actors"]])
        for i, (k, label) in enumerate((("business_rules", "Business rules"), ("assumptions", "Assumptions"), ("constraints", "Constraints"), ("dependencies", "Dependencies")), 2):
            md += f"\n### 2.{i} {label}\n\n" + bullets(analysis[k])
    md += "\n## 3. Functional Requirements\n\n" + table(["ID", "Title", "Actor", "Priority", "Category", "Status"], [[r["req_id"], r["title"], r["actor"], r["priority"], r["category"], r["status"]] for r in fr])
    for r in fr:
        md += f"\n### {r['req_id']} — {r['title']}\n\n{r['description']}\n\n**Actor:** {r['actor']} · **Priority:** {r['priority']} · **Category:** {r['category']} · **Status:** {r['status']}\n\n**Acceptance criteria**\n\n{bullets(r['acceptance_criteria'])}"
        if r.get("depends_on"):
            md += f"\n**Depends on:** {', '.join(r['depends_on'])}\n"
    md += "\n## 4. Non-Functional Requirements\n\n" + table(["ID", "Title", "Priority", "Category", "Status"], [[r["req_id"], r["title"], r["priority"], r["category"], r["status"]] for r in nfr])
    for r in nfr:
        md += f"\n### {r['req_id']} — {r['title']}\n\n{r['description']}\n\n**Priority:** {r['priority']} · **Category:** {r['category']} · **Status:** {r['status']}\n\n**Acceptance criteria**\n\n{bullets(r['acceptance_criteria'])}"
    md += "\n## 5. Open Issues\n\n"
    if analysis:
        md += "### Missing requirements\n\n" + bullets(analysis["missing_requirements"]) + "\n### Potential conflicts\n\n" + bullets(analysis["potential_conflicts"]) + "\n### Ambiguities\n\n" + bullets(analysis["ambiguities"])
    open_q = [c for c in clarifications if not c.get("answer")]
    md += "\n### Unanswered clarification questions\n\n" + bullets([c["question"] for c in open_q])
    answered = [c for c in clarifications if c.get("answer")]
    if answered:
        md += "\n### Clarification decisions\n\n" + table(["Question", "Answer"], [[c["question"], c["answer"]] for c in answered])
    if data.get("tech_stack"):
        md += "\n## 6. Technology Overview\n\n" + table(["Category", "Technology", "Reason"], [[c["category"], c["technology"], c["reason"]] for c in data["tech_stack"]["choices"]])
    if data.get("delivery_plan"):
        plan = data["delivery_plan"]
        budget = plan["budget"]
        timeline = plan["timeline"]
        md += "\n## 7. Delivery Plan\n\n" + plan["executive_summary"] + "\n\n"
        md += f"**Feasibility:** {plan['feasibility']} · **Architecture:** {plan['architecture_recommendation']}\n\n{plan['architecture_reason']}\n\n"
        md += table(["Budget", "Estimate"], [["Stated budget", f"{plan['inputs']['currency']} {budget['stated_budget']:,.0f}"], ["Estimated build cost", f"{plan['inputs']['currency']} {budget['estimated_low']:,.0f}–{budget['estimated_high']:,.0f}"], ["Monthly running cost", f"{plan['inputs']['currency']} {budget['monthly_running_low']:,.0f}–{budget['monthly_running_high']:,.0f}"]])
        md += table(["Timeline", "Estimate"], [["Target", f"{timeline['target_weeks']} weeks"], ["Estimated", f"{timeline['estimated_low_weeks']}–{timeline['estimated_high_weeks']} weeks"], ["Buffer", f"{timeline['buffer_weeks']} weeks"]])
        md += "\n### Scope by phase\n\n" + table(["Feature", "Phase", "Effort", "Rationale"], [[f["feature"], f["phase"], f"{f['effort_hours']} h", f["rationale"]] for f in plan["features"]])
    m = build_matrix(reqs, data.get("behavior"), data.get("api_design"), data.get("database_design"), data.get("test_cases"), data.get("traceability", {}).get("links", []))
    if m["rows"] and any(data.get(k) for k in ("behavior", "api_design", "database_design", "test_cases")):
        md += "\n## 8. Traceability Summary\n\n" + table(["Requirement", "Behavior", "API", "Database", "Tests"], [[r["req_id"], ", ".join(r["behaviors"]), ", ".join(r["apis"]), ", ".join(r["entities"]), ", ".join(r["tests"])] for r in m["rows"]])
        md += f"\n**Coverage:** behavior {m['coverage']['behavior']}% · API {m['coverage']['api']}% · database {m['coverage']['database']}% · tests {m['coverage']['test']}%\n"
    return md


def architecture(project, d) -> str:
    md = _header(project, "System Architecture Document") + f"## Overview\n\n**Style:** {d['style']}\n\n{d['summary']}\n\n## Components\n\n"
    md += table(["ID", "Name", "Type", "Responsibility", "Technologies"], [[c["id"], c["name"], c["type"], c["responsibility"], ", ".join(c["technologies"])] for c in d["components"]])
    names = {c["id"]: c["name"] for c in d["components"]}
    md += "\n## Communication\n\n" + table(["From", "To", "Protocol", "Description"], [[names.get(e["source"]), names.get(e["target"]), e["protocol"], e["description"]] for e in d["connections"]])
    md += "\n## Architecture Diagram (Mermaid)\n\n```\n" + diagrams.architecture_mermaid(d) + "\n```\n\n## Data Flow\n\n"
    for f in d["data_flows"]:
        md += f"### {f['name']}\n\n" + "\n".join(f"{i}. {s}" for i, s in enumerate(f["steps"], 1)) + "\n\n"
    md += f"## Deployment\n\n{d['deployment_description']}\n\n" + table(["Node", "Description", "Components"], [[n["name"], n["description"], ", ".join(n["components"])] for n in d["deployment_nodes"]])
    return md


def database(project, d) -> str:
    md = _header(project, "Database Design Document") + f"**Database:** {d['database_type']}\n\n"
    for e in d["entities"]:
        md += f"## {e['name']}\n\n{e['description']}\n\n" + (f"**Requirements:** {', '.join(e['requirement_ids'])}\n\n" if e["requirement_ids"] else "")
        md += table(["Field", "Type", "Required", "PK", "Unique", "Description"], [[f["name"], f["type"], "yes" if f["required"] else "", "yes" if f["primary_key"] else "", "yes" if f["unique"] else "", f["description"]] for f in e["fields"]])
        if e["indexes"]:
            md += "\n**Indexes**\n\n" + table(["Fields", "Unique", "Reason"], [[", ".join(i["fields"]), "yes" if i["unique"] else "", i["reason"]] for i in e["indexes"]])
        if e["constraints"]:
            md += "\n**Constraints**\n\n" + bullets(e["constraints"])
        md += "\n"
    md += "## Relationships\n\n" + table(["From", "To", "Type", "Via", "Description"], [[r["from_entity"], r["to_entity"], r["type"], r["via_field"], r["description"]] for r in d["relationships"]])
    md += "\n## ER Diagram (Mermaid)\n\n```\n" + diagrams.er_mermaid(d) + "\n```\n"
    return md


def api(project, d) -> str:
    md = _header(project, "API Documentation") + f"**API:** {d['title']} v{d['version']}  \n**Base path:** `{d['base_path']}`  \n**Authentication:** {d['auth_scheme']}\n\n## Endpoint overview\n\n"
    md += table(["ID", "Method", "Path", "Summary", "Auth"], [[e["id"], e["method"], e["path"], e["summary"], "yes" if e["auth_required"] else "no"] for e in d["endpoints"]])
    for e in d["endpoints"]:
        md += f"\n## {e['id']} — {e['method']} {e['path']}\n\n{e['summary']}\n\n{e['description']}\n\n**Authentication:** {'required' if e['auth_required'] else 'not required'} · **Success status:** {e['success_status']}\n\n"
        if e["requirement_ids"]:
            md += f"**Requirements:** {', '.join(e['requirement_ids'])}\n\n"
        for label, key in (("Request parameters", "request_params"), ("Request body", "request_body"), ("Response", "response_fields")):
            if e[key]:
                md += f"**{label}**\n\n" + table(["Name", "Type", "Required", "Description"], [[f["name"], f["type"], "yes" if f["required"] else "", f["description"]] for f in e[key]]) + "\n"
        if e["validation_rules"]:
            md += "**Validation rules**\n\n" + bullets(e["validation_rules"]) + "\n"
        if e["error_responses"]:
            md += "**Errors**\n\n" + table(["Status", "Description"], [[x["status"], x["description"]] for x in e["error_responses"]])
    return md


def behavior(project, d) -> str:
    md = _header(project, "System Behavior Specification") + f"**Model:** {d['name']} · **Initial state:** {d['initial_state']}\n\n## States\n\n"
    md += table(["State", "Final", "Description"], [[s["name"], "yes" if s["is_final"] else "", s["description"]] for s in d["states"]])
    md += "\n## Events\n\n" + table(["Event", "Description"], [[e["name"], e["description"]] for e in d["events"]])
    md += "\n## Transitions (Current State → Event → Condition → Action → Next State)\n\n"
    md += table(["ID", "Current state", "Event", "Condition", "Action", "Next state", "Requirements"], [[t["id"], t["from_state"], t["event"], t["condition"], t["action"], t["to_state"], ", ".join(t["requirement_ids"])] for t in d["transitions"]])
    md += "\n## State Diagram (Mermaid)\n\n```\n" + diagrams.state_mermaid(d) + "\n```\n\n## Model validation\n\n"
    issues = diagrams.validate_behavior(d)
    md += bullets([f"**{i['severity']}**: {i['message']}" for i in issues]) if issues else "No structural issues found.\n"
    return md


def tests(project, d) -> str:
    cases = d["test_cases"]
    md = _header(project, "Test Documentation") + f"**Total test cases:** {len(cases)}\n\n"
    by: dict[str, int] = {}
    for c in cases:
        by[c["test_type"]] = by.get(c["test_type"], 0) + 1
    md += "## Summary by type\n\n" + table(["Type", "Count"], [[k, v] for k, v in sorted(by.items())]) + "\n## Test case overview\n\n"
    md += table(["ID", "Requirement", "Scenario", "Priority", "Type"], [[c["id"], c["requirement_id"], c["scenario"], c["priority"], c["test_type"]] for c in cases])
    for c in cases:
        md += f"\n## {c['id']} — {c['scenario']}\n\n**Requirement:** {c['requirement_id']} · **Priority:** {c['priority']} · **Type:** {c['test_type']}\n\n**Preconditions**\n\n{bullets(c['preconditions'])}\n**Steps**\n\n" + "\n".join(f"{i}. {s}" for i, s in enumerate(c["steps"], 1)) + f"\n\n**Expected results**\n\n{bullets(c['expected_results'])}"
    return md


async def generate(db, project: dict, doc_type: str) -> dict:
    reqs = await requirement_service.list_all(db, project["id"])
    data = await artifact_service.all_data(db, project["id"])
    analysis = data.get("requirements_analysis")
    payload: dict
    if doc_type == "srs":
        if not any(r["kind"] == "functional" for r in reqs):
            raise HTTPException(409, "Generate or add requirements first.")
        clar = await Clarifications(db).find({"project_id": project["id"]}, sort=[("created_at", 1)])
        md = srs(project, reqs, analysis, data, clar)
        payload = {"project": {k: project[k] for k in ("name", "idea", "project_type", "domain", "target_users")}, "analysis": analysis, "requirements": await requirement_service.snapshot_data(db, project["id"]),
                   **{k: data[k] for k in ("delivery_plan", "tech_stack", "architecture", "database_design", "api_design", "behavior", "test_cases") if k in data}}
    else:
        art = NEEDS[doc_type]
        if art not in data:
            raise HTTPException(409, f"Generate the {art.replace('_', ' ')} first.")
        md = {"architecture": architecture, "database": database, "api": api, "behavior": behavior, "tests": tests}[doc_type](project, data[art])
        payload = build_openapi(data[art], project["name"]) if doc_type == "api" else data[art]
    title = f"{DOC_TITLES[doc_type]} — {project['name']}"
    return await Documents(db).insert({"project_id": project["id"], "doc_type": doc_type, "title": title, "markdown": md, "payload": payload})

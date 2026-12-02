import io
import zipfile

from app.utils import diagrams, export, traceability
from app.utils.artifact_ids import assign_ids
from app.utils.diffing import diff_json
from app.utils.openapi import build_openapi

STATE = {"initial_state": "A", "states": [{"name": "A"}, {"name": "B", "is_final": True}, {"name": "C"}],
         "transitions": [{"id": "T-001", "from_state": "A", "event": "go", "to_state": "B", "action": "x", "condition": ""}]}


def test_state_diagram_and_validation():
    assert "S_A --> S_B : go / x" in diagrams.state_mermaid(STATE)
    msgs = [i["message"] for i in diagrams.validate_behavior(STATE)]
    assert any("'C' is unreachable" in m for m in msgs)
    bad = {**STATE, "transitions": STATE["transitions"] + [{"id": "T-002", "from_state": "A", "event": "go", "to_state": "C", "action": "y", "condition": ""}]}
    assert any(i["severity"] == "error" and "Non-deterministic" in i["message"] for i in diagrams.validate_behavior(bad))


def test_er_and_architecture_diagrams():
    er = diagrams.er_mermaid({"entities": [{"name": "User", "fields": [{"name": "_id", "type": "ObjectId", "primary_key": True}]}, {"name": "Order Item", "fields": [{"name": "id", "type": "int"}]}],
                              "relationships": [{"from_entity": "User", "to_entity": "Order Item", "type": "one-to-many", "description": "has"}]})
    assert "E_User ||--o{ E_Order_Item" in er and "ObjectId _id PK" in er
    arch = diagrams.architecture_mermaid({"components": [{"id": "web", "name": 'Web "App"', "type": "ui"}, {"id": "api", "name": "API", "type": "svc"}], "connections": [{"source": "web", "target": "api", "protocol": "HTTPS"}]})
    assert "c_web -->|\"HTTPS\"| c_api" in arch and '"App"' not in arch


def test_traceability_matrix_and_impact():
    reqs = [{"req_id": "FR-001", "title": "a", "kind": "functional", "depends_on": []}, {"req_id": "FR-002", "title": "b", "kind": "functional", "depends_on": ["FR-001"]},
            {"req_id": "FR-003", "title": "c", "kind": "functional", "status": "rejected", "depends_on": []}]
    m = traceability.build_matrix(reqs, {"transitions": [{"id": "T-001", "requirement_ids": ["FR-001"]}]}, {"endpoints": [{"id": "API-001", "requirement_ids": [], "transition_ids": ["T-001"], "entities": ["U"]}]},
                                  {"entities": [{"name": "U", "requirement_ids": []}]}, {"test_cases": [{"id": "TC-001", "requirement_id": "FR-001"}]},
                                  [{"requirement_id": "FR-002", "kind": "test", "target": "TC-001"}])
    assert [r["req_id"] for r in m["rows"]] == ["FR-001", "FR-002"]  # rejected excluded
    r1 = m["rows"][0]
    assert r1["behaviors"] == ["T-001"] and r1["apis"] == ["API-001"] and r1["entities"] == ["U"] and r1["tests"] == ["TC-001"] and r1["missing"] == []
    assert m["rows"][1]["tests"] == ["TC-001"] and m["rows"][1]["missing"] == ["behavior", "api", "database"]
    assert {x["req_id"] for x in m["missing"]} == {"FR-002"}
    assert traceability.impact("FR-001", reqs, m)["dependent_requirements"] == ["FR-002"]


def test_diff_and_ids():
    d = diff_json({"functional": [{"req_id": "FR-001", "title": "a"}]}, {"functional": [{"req_id": "FR-001", "title": "b"}, {"req_id": "FR-002", "title": "n"}]})
    assert {(c["path"], c["op"]) for c in d} == {("functional[FR-001].title", "changed"), ("functional[FR-002]", "added")}
    out = assign_ids("test_cases", {"test_cases": [{"id": "TC-002"}, {"id": ""}, {}]})
    assert [t["id"] for t in out["test_cases"]] == ["TC-002", "TC-001", "TC-003"]


def test_openapi():
    o = build_openapi({"title": "T", "version": "2", "base_path": "/api", "endpoints": [{"id": "API-001", "method": "GET", "path": "/items/{id}", "summary": "Get", "success_status": 200,
                       "auth_required": True, "request_params": [], "request_body": [], "response_fields": [{"name": "id", "type": "ObjectId", "required": True}], "error_responses": [{"status": 404, "description": "nf"}]}]})
    op = o["paths"]["/api/items/{id}"]["get"]
    assert op["parameters"][0]["in"] == "path" and "404" in op["responses"] and op["security"]


def test_exports_are_valid_files():
    md = "# T\n\nSome **bold** text.\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n- item\n\n```\ncode\n```\n"
    assert export.to_pdf(md, "T").startswith(b"%PDF")
    z = zipfile.ZipFile(io.BytesIO(export.to_docx(md)))
    assert "word/document.xml" in z.namelist() and b"bold" in z.read("word/document.xml")

"""API design artifact -> OpenAPI 3.0 document."""
import re

_TYPES = {"string": "string", "str": "string", "text": "string", "integer": "integer", "int": "integer", "number": "number", "float": "number", "boolean": "boolean", "bool": "boolean",
          "array": "array", "list": "array", "object": "object", "date": "string", "datetime": "string", "objectid": "string", "id": "string", "uuid": "string", "email": "string"}


def _schema(t: str) -> dict:
    t = (t or "string").lower().strip()
    base = t.split("[")[0].split("<")[0]
    s = {"type": _TYPES.get(base, "string")}
    if base in ("datetime",):
        s["format"] = "date-time"
    if base == "date":
        s["format"] = "date"
    if base == "array":
        s["items"] = {"type": "string"}
    return s


def _obj(fields: list[dict]) -> dict:
    props = {f["name"]: {**_schema(f.get("type")), **({"description": f["description"]} if f.get("description") else {})} for f in fields}
    req = [f["name"] for f in fields if f.get("required")]
    out = {"type": "object", "properties": props}
    if req:
        out["required"] = req
    return out


def build_openapi(api: dict, project_name: str = "") -> dict:
    paths: dict = {}
    base = (api.get("base_path") or "").rstrip("/")
    for e in api.get("endpoints", []):
        params = []
        names = set(re.findall(r"\{(\w+)\}", e["path"]))
        for n in names:
            params.append({"name": n, "in": "path", "required": True, "schema": {"type": "string"}})
        for p in e.get("request_params", []):
            if p["name"] in names:
                continue
            loc = (p.get("location") or "query").lower()
            params.append({"name": p["name"], "in": loc if loc in ("query", "header", "path") else "query", "required": bool(p.get("required")) or loc == "path",
                           "description": p.get("description", ""), "schema": _schema(p.get("type"))})
        op: dict = {"operationId": e["id"].replace("-", "_"), "summary": e["summary"], "description": e.get("description", ""), "parameters": params, "responses": {}}
        if e.get("request_body") and e["method"] in ("POST", "PUT", "PATCH"):
            op["requestBody"] = {"required": True, "content": {"application/json": {"schema": _obj(e["request_body"])}}}
        ok = str(e.get("success_status", 200))
        op["responses"][ok] = {"description": "Success", **({"content": {"application/json": {"schema": _obj(e["response_fields"])}}} if e.get("response_fields") else {})}
        for er in e.get("error_responses", []):
            op["responses"].setdefault(str(er["status"]), {"description": er.get("description") or "Error"})
        if e.get("validation_rules"):
            op["x-validation-rules"] = e["validation_rules"]
        if e.get("requirement_ids"):
            op["x-requirements"] = e["requirement_ids"]
        if e.get("auth_required", True):
            op["security"] = [{"bearerAuth": []}]
        paths.setdefault(base + e["path"], {})[e["method"].lower()] = op
    return {"openapi": "3.0.3", "info": {"title": api.get("title") or project_name or "API", "version": api.get("version") or "1.0.0"}, "paths": paths,
            "components": {"securitySchemes": {"bearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}}}}

# Architecture notes

```
React + TypeScript (Vite)            FastAPI                                  MongoDB
 pages ─ hooks ─ services(Axios) ──► api/v1 routers ─► services ─► repositories ─► collections
        TanStack Query cache            │                  │
        SSE (fetch) for chat            │                  └─► ai/orchestrator ─► LLMProvider (Ollama | Transformers | mock)
                                        └─ owned_project dependency = project isolation        │
                                                                                      prompts · validator · json_repair · tasks
```

## Layering rules
* `api/` only parses requests, enforces auth and calls services.
* `services/` own business rules and orchestrate repositories and the AI engine.
* `ai/` never imports repositories or FastAPI: tasks take a plain `TaskContext` and return validated data; `generation_service` does persistence.
* `schemas/artifacts.py` is the single definition of every artifact. It validates AI output *and* user edits.

## Data model
See `backend/app/models/__init__.py`. Notable: one `artifacts` document per (project, type) with `version` and `stale`; every change appends to `artifact_versions`;
requirements are individual documents (`req_id` = FR-001/NFR-001) with their own `requirement_changes` log and are snapshotted into the version history as type `requirements`.

## Security
Argon2 password hashing · short-lived access JWT + rotating, revocable refresh tokens (stored hashed by jti) · password reset tokens stored hashed with expiry ·
CORS restricted to configured origins · security headers · typed request validation (prevents NoSQL operator injection) · generic 500 responses (details go to the admin error log) ·
AI internals/paths never returned to clients · production start refuses the default JWT secret.

## Performance
Ollama manages a resident model process · asynchronous generation serialized behind a provider lock · streaming chat over SSE · background jobs with polling ·
prompt token budgeting · per-call latency/token metrics. The optional Transformers provider supports MPS with automatic CPU fallback.

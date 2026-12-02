# REQAI — AI-powered requirements engineering and system design

REQAI turns a plain-language software idea into validated requirements, technology recommendations, architecture, database and API designs,
behavior models, test cases, traceability and exportable documentation. A **local Qwen3 4B model served by Ollama** does the AI work; nothing leaves your machine.

* **Frontend:** React 18 + TypeScript (strict) + Vite + Tailwind + React Router + Axios + TanStack Query + React Hook Form + Zod + Lucide
* **Backend:** Python 3.11+ + FastAPI + Pydantic v2 + Uvicorn + PyMongo Async + JWT + Argon2
* **Database:** MongoDB (local; Atlas-compatible via `MONGODB_URI`)
* **AI:** local Qwen via Ollama's local HTTP API, with streamed chat and schema-validated JSON generation

> This is a **new, separate project**. It does not import, modify or delete anything from your old SpecAI folder.

---------------------------------------------------------------------

## 1. Prerequisites (macOS, Apple Silicon)

| Tool | Version | Install |
<<<<<<< HEAD

=======
>>>>>>> a056722ecb7d6de11134416bb4522d20173a649d
|---|---|---|
| Python | 3.11+ | `brew install python@3.11` |
| Node.js | 20+ | `brew install node` |
| MongoDB | 6+ | `brew tap mongodb/brew && brew install mongodb-community && brew services start mongodb-community` |
| Ollama | preinstalled | `ollama pull qwen3:4b` |

## 2. Install

```bash
cd REQAI
scripts/setup.sh          # creates backend/.venv, installs Python + npm deps, creates backend/.env (random JWT secret) and frontend/.env
```

## 3. Download the REQAI model in Ollama

```bash
ollama pull qwen3:4b
ollama list
ollama run qwen3:4b
```

Ollama stores model data in its own model directory, outside this project. In `backend/.env`, the defaults select `AI_PROVIDER=ollama`, `OLLAMA_BASE_URL=http://localhost:11434`, and `OLLAMA_MODEL=qwen3:4b`.

Optional: set `ADMIN_EMAIL` and `ADMIN_PASSWORD` in `backend/.env` to have an administrator account created at startup.

Verify the real model works **before** using the UI (loads the model, chats, generates + validates real structured requirements):

```bash
cd backend && source .venv/bin/activate && python ../scripts/smoke_ollama.py
```

## 3b. Run

```bash
scripts/start.sh          # checks MongoDB, starts the API on :8000 and the web app on :5173
```

Open **http://localhost:5173**, register, create a project and follow the *Overview* checklist. API docs (dev only): http://localhost:8000/docs

Run the two halves separately if you prefer:

```bash
cd backend  && source .venv/bin/activate && uvicorn app.main:app --reload --port 8000
cd frontend && npm run dev
```

## 4. Tests

```bash
scripts/test.sh           # backend pytest, frontend typecheck + vitest + production build
# or individually
cd backend && source .venv/bin/activate && pytest
cd frontend && npm run typecheck && npm test && npm run build
```

Backend tests run against an in-memory database and a deterministic **mock provider** (`AI_PROVIDER=mock`) so they need neither MongoDB nor the model.
The mock is *not* a language model — it exists so the whole pipeline (jobs, validation, persistence, traceability, exports, auth, isolation) is testable.
`scripts/smoke_ollama.py` checks the real local model, chat, and structured requirements generation.

---------------------------------------------------------------------

## 5. What is where

```
REQAI/
├── backend/app
│   ├── main.py            app factory, lifespan (DB, indexes, admin seed, model preload), middleware
│   ├── core/              config, security (Argon2, JWT), database, logging
│   ├── api/v1/            one router per module (auth, projects, chat, requirements, artifacts, jobs, versions, documents, support, admin, ai)
│   ├── schemas/           Pydantic models: API I/O and AI-artifact schemas (shared by AI validation and user edits)
│   ├── repositories/      data-access layer (one class per collection, project/owner scoping)
│   ├── services/          business logic: auth, projects, requirements, artifacts+versions, generation jobs, chat, documents, usage
│   ├── ai/                provider-independent AI engine (see below)
│   ├── utils/             diagrams (Mermaid), traceability, diffing, OpenAPI builder, DOCX/PDF export
│   └── tests/             pytest suite
├── frontend/src           app/ pages/ components/{ui,layout,common} hooks/ services/ types/ schemas/ context/ utils/ test/
├── scripts/               setup, start, test, smoke_ollama, backup_specai_db
└── docs/                  ARCHITECTURE.md, VERIFICATION.md
```

### The AI engine (`backend/app/ai`)

| File | Responsibility |
|---|---|
| `ollama_service.py` | Calls the local Ollama API, streams chat, requests JSON for structured tasks, records latency and token usage |
| `qwen_service.py` | Optional direct Transformers provider with MPS/CPU fallback and streaming |
| `mock_provider.py` | Deterministic test provider |
| `prompts.py` / `prompt_service.py` | All prompt text (separate from business logic), context building, prompt-token budgeting |
| `orchestrator.py` | Structured generation: prefill `{`, parse, validate, repair prompt + retry with smaller output, usage stats |
| `json_repair.py`, `ai_validator.py` | Extract/repair JSON (fences, trailing commas, truncation) and validate with Pydantic. **Invalid output is never saved.** |
| `tasks/*.py` | One module per artifact; each has a normalizer that fixes dangling references, invalid requirement IDs, duplicates |
| `rag.py` | Project-scoped TF-IDF retrieval for chat (swap for embeddings later) |

Swapping the model or provider means implementing the small `LLMProvider` protocol (`ai_types.py`); nothing outside `ai/` changes. Ollama keeps the model resident and reuses it across requests. For the optional direct Transformers provider, install `backend/requirements-transformers.txt` and set `AI_PROVIDER=qwen`; its LoRA adapter setting remains available.

### How generation works

Long AI work runs as **background jobs** (`POST /projects/{id}/generate/{task}` → poll `GET /jobs/{id}`), so requests never block and the UI shows progress.
Each job: build project-scoped context → call the model (several small, focused calls are more reliable on small JSON than one huge document) →
validate/normalize → save as a new **version** → record latency, tokens and memory in the admin AI-usage log.

### Key behaviors

* **Approved requirements are protected.** Regenerating keeps approved and manually-added requirements unless you explicitly confirm an overwrite.
* **Staleness.** Editing requirements marks downstream designs "out of date" until you regenerate or review them.
* **Versioning.** Every AI generation, manual edit and restore is a version; compare any version with the current state (with affected artifacts) and restore.
* **Traceability** (Requirement → Behavior → API → Database → Test) is computed live from the artifacts, with coverage, gap detection, orphan detection and change-impact analysis (including `depends_on`).
* **Isolation.** Every project route depends on one ownership check; all child data is keyed by project; administrators see project *metadata* only.

---------------------------------------------------------------------

## 6. Configuration (`backend/.env`)

See `backend/.env.example` — every setting is documented there. The important ones:

| Variable | Default | Meaning |
|---|---|---|
| `AI_PROVIDER` | `ollama` | `ollama` (recommended), optional `qwen` (Transformers), or `mock` (tests only) |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Local Ollama API address |
| `OLLAMA_MODEL` | `qwen3:4b` | Installed Ollama model tag |
| `OLLAMA_NUM_CTX` | `8192` | Context window used per request to limit memory use |
| `AI_PRELOAD` | `true` | check Ollama/model availability at startup; Ollama loads weights on demand |
| `AI_MAX_NEW_TOKENS_JSON` | 1600 | output budget per structured call |
| `AI_TIMEOUT_SECONDS` | 420 | per-call generation timeout |
| `DEV_EXPOSE_RESET_TOKEN` | `false` (`true` in the example) | no email server exists; in dev the reset token is shown on screen |

## 7. Running well on an 8 GB MacBook M1

* Ollama manages acceleration and model memory. Qwen3 4B is about 2.5 GB on disk; close memory-heavy apps if generation is slow or macOS reports memory pressure.
* Generation is serialized (one model call at a time) by design; a full requirements run is 3 calls, test generation is one call per 3 requirements.
  Expect minutes, not seconds, for the larger artifacts — the UI shows progress.
* Lower `AI_MAX_NEW_TOKENS_JSON` (e.g. 1200) if memory pressure is high. Admin → *Settings* changes token/temperature limits live; Admin → *Overview* shows memory.
* MongoDB itself is light (~100–200 MB).

## 8. Limitations and design decisions (please read)

* **Small-model quality.** Qwen3 4B can write plausible but shallow or occasionally wrong content. That is why output is validated, normalized and
  reviewable, and why requirements need human approval. Treat results as a strong first draft.
* **Password reset has no email.** There is no mail server in a local-first app. In development the token is displayed; configure `DEV_EXPOSE_RESET_TOKEN=false` and add an email sender before any real deployment.
* **Artifact editing is JSON-based** (validated server-side, versioned). Requirements have full form-based editing; designs can be edited through the validated JSON editor rather than bespoke visual editors.
* **Diagrams** are generated from structured data as Mermaid and rendered in the browser (architecture flowchart, ER diagram, state diagram).
* **RAG** uses lightweight TF-IDF retrieval over the project's own text (no embedding model, to save memory). The interface is ready for embeddings.
* **LoRA fine-tuning** is *supported* (adapter loading, provider-independent design, schema-validated outputs usable as training data) but no training pipeline is included.
* **SpecAI data migration.** Your old SpecAI source was not available to me, so no automatic importer was written. `scripts/backup_specai_db.sh <db>` takes a read-only
  backup of your old database; once you share the old collection shapes an importer is a small script. The old folder is never touched.
* Rate limiting is in-memory (per process) and only on auth endpoints.

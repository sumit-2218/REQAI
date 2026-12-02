# Verification status — read this first

The application was written in a sandbox **without network access** (no `pip install`, no `npm install`, no MongoDB, no Qwen weights, no Apple Silicon).
So some checks could be executed there and others could not. Nothing below is claimed beyond what was actually run.

## Executed and passing in the sandbox
| Check | Result |
|---|---|
| Python syntax of every backend module and test | pass |
| Static check of all backend modules: undefined names, missing/incorrect `from app… import` targets | 0 problems |
| Pure-Python unit tests (`tests/test_utils.py`): Mermaid diagrams, behavior validation, traceability matrix/impact, JSON diff, ID assignment, OpenAPI builder, **real PDF + DOCX generation** | 6 / 6 pass |
| JSON repair (fences, trailing commas, Python literals, truncated output) | pass on all cases tried |
| Prompt builder for all 10 AI tasks, prompt-budget trimming, in-memory DB + repository layer | pass |
| Frontend: all 61 `.ts/.tsx` files parse (esbuild) | 0 syntax errors |
| Frontend: TypeScript strict type-check of the whole `src/` tree using stub declarations for React, Router, TanStack Query, Axios, RHF (real `zod`, `clsx`, `mermaid` types) | 0 errors in project code |
| Frontend: Zod form-schema tests and formatting tests, executed with real Zod | 8 / 8 pass |

## NOT executed — you must run these on your Mac
| Check | How |
|---|---|
| `pip install` of the backend stack and the **pytest suite** (auth, isolation, full workflow, AI retry/repair, chat/SSE, admin, support — ~45 tests) | `scripts/test.sh` or `cd backend && pytest` |
| `npm install`, `npm run build` (real `tsc` + Vite), **vitest** component tests | `cd frontend && npm run typecheck && npm test && npm run build` |
| MongoDB connectivity, real indexes, real PyMongo async behavior | start the API; the log shows "Connected to MongoDB" |
| **Real Ollama integration**: local model check, generation, structured output validation | `python ../scripts/smoke_ollama.py` (run from `backend/` with the venv active) |
| Browser behavior (Mermaid rendering, SSE streaming through the Vite proxy, mobile layout) | manual walkthrough |

Because the backend tests were written without being able to execute them, **expect to find and fix a small number of issues on the first run**
(typically a wrong assumption about a library signature). The most likely places: PyMongo async cursor usage in `repositories/base.py`,
Ollama must be running and `qwen3:4b` must appear in `ollama list`. Run `scripts/smoke_ollama.py` first to confirm real model chat and structured generation.

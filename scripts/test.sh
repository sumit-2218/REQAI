#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/backend" && source .venv/bin/activate && python -m pytest -q
cd "$ROOT/frontend" && npm run typecheck && npm test && npm run build

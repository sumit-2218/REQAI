#!/usr/bin/env bash
# One-time setup for macOS (Apple Silicon). Creates backend venv, installs deps, installs frontend deps.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/backend"
PY=${PYTHON:-python3.11}
command -v "$PY" >/dev/null || PY=python3
"$PY" -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements-dev.txt
[ -f .env ] || { cp .env.example .env; sed -i '' "s|^JWT_SECRET=.*|JWT_SECRET=$(python -c 'import secrets;print(secrets.token_urlsafe(48))')|" .env; echo "Created backend/.env with a random JWT_SECRET"; }
cd "$ROOT/frontend"
[ -f .env ] || cp .env.example .env
npm install
echo
echo "Setup complete. Ollama must be running and Ollama model qwen3:4b must be installed."
echo "Next: ollama pull qwen3:4b (if needed), then scripts/start.sh"

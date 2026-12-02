#!/usr/bin/env bash
# Starts MongoDB check, backend (port 8000) and frontend (port 5173).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
if ! (echo > /dev/tcp/127.0.0.1/27017) 2>/dev/null; then
  echo "MongoDB is not running on localhost:27017."
  echo "Start it with:  brew services start mongodb-community   (or run mongod yourself)"; exit 1
fi
cd "$ROOT/backend" && source .venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8000 &
BACK=$!
trap 'kill $BACK 2>/dev/null' EXIT
cd "$ROOT/frontend" && npm run dev

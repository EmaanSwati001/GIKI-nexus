#!/usr/bin/env bash
# GIKI Nexus single-server mode (macOS / Linux): builds the frontend and serves
# everything from FastAPI on http://127.0.0.1:8000
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"

if [ ! -d frontend/node_modules ]; then
  echo "Installing frontend dependencies..."
  npm ci --prefix frontend
fi
npm run build --prefix frontend

echo "GIKI Nexus: http://127.0.0.1:8000"
exec "$PYTHON" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

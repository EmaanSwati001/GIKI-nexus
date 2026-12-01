#!/usr/bin/env bash
# GIKI Nexus development mode (macOS / Linux): FastAPI on :8000 + Vite on :5173.
# Ctrl+C stops both.
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"

if [ ! -d frontend/node_modules ]; then
  echo "Installing frontend dependencies..."
  npm ci --prefix frontend
fi

trap 'kill 0' INT TERM EXIT
"$PYTHON" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload &
npm run dev --prefix frontend &
echo "Frontend: http://localhost:5173   Backend: http://127.0.0.1:8000"
wait

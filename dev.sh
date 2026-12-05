#!/usr/bin/env bash
# One command: install what is missing, then run FastAPI (API_PORT, default 8000) and Vite (PORT, default 5173).
# ./dev.sh --setup  only installs (used by .logicpacks/pack.yaml and ./start.sh).
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -x .venv/bin/python ]; then
  if command -v uv >/dev/null 2>&1; then uv venv -q .venv; else python3 -m venv .venv; fi
fi
if ! .venv/bin/python -c "import fastapi, uvicorn" 2>/dev/null; then
  if command -v uv >/dev/null 2>&1; then uv pip install -q --python .venv/bin/python -r backend/requirements.txt
  else .venv/bin/python -m pip install -q -r backend/requirements.txt; fi
fi
[ -d frontend/node_modules ] || (cd frontend && npm install --no-audit --no-fund)

[ "${1:-}" = "--setup" ] && exit 0

export API_PORT="${API_PORT:-8000}" PORT="${PORT:-5173}"
.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port "$API_PORT" --reload --reload-dir backend &
API_PID=$!
trap 'kill $API_PID 2>/dev/null || true' EXIT INT TERM
echo "API  http://127.0.0.1:$API_PORT/api/health"
echo "App  http://127.0.0.1:$PORT"
cd frontend && npm run dev

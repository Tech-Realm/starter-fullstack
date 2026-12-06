#!/usr/bin/env bash
# One command: install what is missing, then run FastAPI (API_PORT, default 8380) and Vite (PORT, default 5380).
# ./dev.sh --setup  only installs (used by npm test and .logicpacks/pack.yaml).
# ./dev.sh --serve  builds the UI once and serves everything from FastAPI on PORT (default 8380), like the Docker image.
set -euo pipefail
cd "$(dirname "$0")"

PY=backend/.venv/bin/python
if [ ! -x "$PY" ]; then
  if command -v uv >/dev/null 2>&1; then uv venv -q --python 3.12 backend/.venv 2>/dev/null || uv venv -q backend/.venv
  else python3 -m venv backend/.venv; fi
fi
if ! $PY -c "import fastapi, uvicorn, pytest, httpx" 2>/dev/null; then
  if command -v uv >/dev/null 2>&1; then uv pip install -q --python $PY -r backend/requirements-dev.txt
  else $PY -m pip install -q -r backend/requirements-dev.txt; fi
fi
[ -d frontend/node_modules ] || (cd frontend && npm install --no-audit --no-fund)

[ "${1:-}" = "--setup" ] && exit 0

if [ "${1:-}" = "--serve" ]; then
  [ -f frontend/dist/index.html ] || (cd frontend && npm run build)
  cd backend && exec ../$PY -m uvicorn main:app --host "${HOST:-127.0.0.1}" --port "${PORT:-8380}"
fi

export API_PORT="${API_PORT:-8380}" PORT="${PORT:-5380}"
# The API runs from inside backend/ (the same way the deploy platform runs it). DEMO_MODE=1 ./dev.sh tries the public-demo behaviour.
(cd backend && exec ../$PY -m uvicorn main:app --host 127.0.0.1 --port "$API_PORT" --reload) &
API_PID=$!
trap 'kill $API_PID 2>/dev/null || true' EXIT INT TERM
echo "API  http://127.0.0.1:$API_PORT/api/health"
echo "App  http://127.0.0.1:$PORT"
cd frontend && npm run dev

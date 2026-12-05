#!/usr/bin/env bash
# Production-style single port: build the UI once, then FastAPI serves it and the API on PORT (default 8000).
set -euo pipefail
cd "$(dirname "$0")"
./dev.sh --setup
[ -f frontend/dist/index.html ] || (cd frontend && npm run build)
exec .venv/bin/python -m uvicorn backend.main:app --host "${HOST:-127.0.0.1}" --port "${PORT:-8000}"

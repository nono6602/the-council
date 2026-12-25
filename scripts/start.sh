#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [ ! -x ".venv/bin/python" ]; then
  python3 -m venv .venv
fi

if ! .venv/bin/python -c "import fastapi, uvicorn, httpx, aiosqlite" >/dev/null 2>&1; then
  .venv/bin/python -m pip install -r server/requirements.txt
fi

if [ ! -d "node_modules" ]; then
  npm install
fi

if [ ! -f "dist/index.html" ] || [ "${COUNCIL_REBUILD:-0}" = "1" ]; then
  npm run build
fi

if [ -z "${COUNCIL_NO_BROWSER:-}" ] && command -v open >/dev/null 2>&1; then
  (sleep 2 && open "http://127.0.0.1:5173") &
fi

exec ./scripts/dev.sh


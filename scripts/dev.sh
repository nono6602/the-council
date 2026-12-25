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

mkdir -p .run
cleanup() {
  [ -n "${BACK_PID:-}" ] && kill "$BACK_PID" 2>/dev/null || true
  [ -n "${FRONT_PID:-}" ] && kill "$FRONT_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

.venv/bin/uvicorn server.app.main:app --host 127.0.0.1 --port 8791 > .run/backend.log 2>&1 &
BACK_PID=$!
npm run dev -- --port 5173 > .run/frontend.log 2>&1 &
FRONT_PID=$!

echo "THE COUNCIL is starting:"
echo "  App:      http://127.0.0.1:5173"
echo "  API:      http://127.0.0.1:8791/docs"
echo "  Logs:     .run/backend.log and .run/frontend.log"
echo "Press Ctrl+C to stop both."

while kill -0 "$BACK_PID" 2>/dev/null && kill -0 "$FRONT_PID" 2>/dev/null; do
  sleep 1
done


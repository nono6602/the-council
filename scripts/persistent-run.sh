#!/bin/zsh
set -euo pipefail

RUNTIME_DIR="$(cd "$(dirname "$0")" && pwd)"
RUN_DIR="$RUNTIME_DIR/backend/.run"

mkdir -p "$RUN_DIR" "$RUNTIME_DIR/backend/data"
export PATH="$HOME/.local/share/pi-node/node-v22.23.2-darwin-arm64/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export COUNCIL_DATA_DIR="$RUNTIME_DIR/backend/data"

cleanup() {
  [[ -n "${BACK_PID:-}" ]] && kill "$BACK_PID" 2>/dev/null || true
  [[ -n "${FRONT_PID:-}" ]] && kill "$FRONT_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

cd "$RUNTIME_DIR/backend"
"$RUNTIME_DIR/.venv/bin/python" -m uvicorn server.app.main:app \
  --host 127.0.0.1 --port 8791 >> "$RUN_DIR/backend.log" 2>&1 &
BACK_PID=$!

node "$RUNTIME_DIR/server.mjs" >> "$RUN_DIR/frontend.log" 2>&1 &
FRONT_PID=$!

while kill -0 "$BACK_PID" 2>/dev/null && kill -0 "$FRONT_PID" 2>/dev/null; do
  sleep 1
done

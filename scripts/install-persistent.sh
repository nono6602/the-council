#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RUNTIME_DIR="$HOME/Library/Application Support/THE-COUNCIL-Preview"
PLIST_SOURCE="$ROOT/scripts/com.thecouncil.preview.plist"
PLIST_TARGET="$HOME/Library/LaunchAgents/com.thecouncil.preview.plist"

cd "$ROOT"

if [[ "${COUNCIL_SKIP_BUILD:-0}" != "1" ]]; then
  npm run build
fi

mkdir -p "$RUNTIME_DIR/backend" "$RUNTIME_DIR/site" "$RUNTIME_DIR/backend/data"
chmod 700 "$RUNTIME_DIR"

rsync -a --delete "$ROOT/dist/" "$RUNTIME_DIR/site/"
rsync -a --delete "$ROOT/server/" "$RUNTIME_DIR/backend/server/"
cp "$ROOT/.env.example" "$RUNTIME_DIR/backend/.env.example"
if [[ -f "$ROOT/.env" ]]; then
  install -m 600 "$ROOT/.env" "$RUNTIME_DIR/backend/.env"
fi

if [[ ! -f "$RUNTIME_DIR/backend/data/council.db" && -f "$ROOT/data/council.db" ]]; then
  cp "$ROOT/data/council.db" "$RUNTIME_DIR/backend/data/council.db"
fi

if [[ ! -x "$RUNTIME_DIR/.venv/bin/python" ]]; then
  rsync -a "$ROOT/.venv/" "$RUNTIME_DIR/.venv/"
fi

cp "$ROOT/scripts/persistent-server.mjs" "$RUNTIME_DIR/server.mjs"
cp "$ROOT/scripts/persistent-run.sh" "$RUNTIME_DIR/run.sh"
chmod 755 "$RUNTIME_DIR/run.sh"

plutil -lint "$PLIST_SOURCE"
mkdir -p "$HOME/Library/LaunchAgents"
cp "$PLIST_SOURCE" "$PLIST_TARGET"

uid="$(id -u)"
launchctl bootout "gui/$uid/com.thecouncil.preview" 2>/dev/null || true
: > /tmp/the-council-launch.out.log
: > /tmp/the-council-launch.err.log
launchctl bootstrap "gui/$uid" "$PLIST_TARGET"

for _ in {1..30}; do
  if curl -fsS http://127.0.0.1:8791/api/health >/dev/null 2>&1 &&
    curl -fsS http://127.0.0.1:5173/ >/dev/null 2>&1; then
    echo "THE COUNCIL persistent preview is ready: http://127.0.0.1:5173"
    exit 0
  fi
  sleep 0.5
done

echo "THE COUNCIL did not become ready in time." >&2
echo "Check /tmp/the-council-launch.err.log and $RUNTIME_DIR/backend/.run/." >&2
exit 1

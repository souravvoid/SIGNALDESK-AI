#!/usr/bin/env bash
# SignalDesk AI — one-command launcher.
#
# Every run asks which FREE provider to use (or no key / mock mode), reads
# the API key hidden (never echoed, never written to disk or any file),
# exports it only into the backend process environment, then starts:
#   backend  uvicorn  http://127.0.0.1:${BACKEND_PORT:-8011}
#   frontend vite dev http://localhost:${FRONTEND_PORT:-5173}/signaldesk
# Ctrl+C stops both.
set -euo pipefail
cd "$(dirname "$0")"

BACKEND_PORT="${BACKEND_PORT:-8011}"
FRONTEND_PORT="${FRONTEND_PORT:-5173}"

echo "SignalDesk AI — choose inference provider:"
echo "  1) OpenRouter FREE model   (default: meta/muse-ember-1.1:free)"
echo "  2) NVIDIA free API         (default: meta/llama-3.3-70b-instruct)"
echo "  3) No key — mock mode      (full demo, labelled MOCK, $0)"
read -r -p "Choice [1/2/3, Enter=3 mock]: " choice || choice=""

unset OPENROUTER_API_KEY NVIDIA_API_KEY || true
export SIGNALDESK_MOCK=false

case "${choice:-3}" in
  1)
    export SIGNALDESK_PROVIDER="openrouter"
    read -r -p "OpenRouter model [meta/muse-ember-1.1:free]: " model || model=""
    export SIGNALDESK_MODEL="${model:-meta/muse-ember-1.1:free}"
    read -r -s -p "Paste OpenRouter API key (hidden, Enter for mock): " key || key=""
    echo
    if [ -z "${key:-}" ]; then
      echo "No key entered -> mock mode."
      export SIGNALDESK_MOCK=true
    else
      export OPENROUTER_API_KEY="$key"
      unset key
    fi
    ;;
  2)
    export SIGNALDESK_PROVIDER="nvidia"
    read -r -p "NVIDIA model [meta/llama-3.3-70b-instruct]: " model || model=""
    export SIGNALDESK_MODEL="${model:-meta/llama-3.3-70b-instruct}"
    read -r -s -p "Paste NVIDIA API key from build.nvidia.com (hidden, Enter for mock): " key || key=""
    echo
    if [ -z "${key:-}" ]; then
      echo "No key entered -> mock mode."
      export SIGNALDESK_MOCK=true
    else
      export NVIDIA_API_KEY="$key"
      unset key
    fi
    ;;
  *)
    choice="3"
    export SIGNALDESK_PROVIDER="auto"
    export SIGNALDESK_MOCK=true
    ;;
esac

if [ "$SIGNALDESK_MOCK" = "true" ]; then
  MODE="MOCK (no API key)"
else
  MODE="LIVE provider=$SIGNALDESK_PROVIDER model=$SIGNALDESK_MODEL"
fi

for port in "$BACKEND_PORT" "$FRONTEND_PORT"; do
  if ss -ltn 2>/dev/null | grep -q ":$port "; then
    echo "ERROR: port $port is already in use. Stop that process or set BACKEND_PORT/FRONTEND_PORT." >&2
    exit 1
  fi
done

export DATABASE_URL="${DATABASE_URL:-sqlite:///./signaldesk.db}"

echo
echo "Mode:    $MODE"
echo "Backend: http://127.0.0.1:$BACKEND_PORT"
echo "App:     http://localhost:$FRONTEND_PORT/signaldesk   (use 'localhost', not 127.0.0.1 — CORS)"
echo "Stop:    Ctrl+C"
echo

setsid bash -c "cd backend && exec uv run uvicorn app.main:app --host 127.0.0.1 --port $BACKEND_PORT" &
BACKEND_PID=$!
setsid bash -c "cd frontend && VITE_API_URL=http://127.0.0.1:$BACKEND_PORT exec bun run dev --host 127.0.0.1 --port $FRONTEND_PORT" &
FRONTEND_PID=$!

cleanup() {
  echo
  echo "Stopping SignalDesk..."
  kill -TERM -- "-$BACKEND_PID" "-$FRONTEND_PID" 2>/dev/null || true
  kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
  wait "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

# Wait until backend health responds (or ~30s), then keep both in foreground.
for _ in $(seq 1 30); do
  if curl -s -m 2 "http://127.0.0.1:$BACKEND_PORT/api/v1/signaldesk/health" >/dev/null 2>&1; then
    echo "Backend healthy. Open http://localhost:$FRONTEND_PORT/signaldesk"
    break
  fi
  sleep 1
done

wait "$BACKEND_PID" "$FRONTEND_PID"

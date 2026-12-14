#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi

if ! .venv/bin/python -c "import fastapi, uvicorn" >/dev/null 2>&1; then
  .venv/bin/pip install -r requirements.txt
fi

if [[ ! -d web/node_modules ]]; then
  (cd web && npm install)
fi

if lsof -nP -iTCP:8000 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "Port 8000 is already in use. Stop that process, then run this again." >&2
  exit 1
fi

api_pid=""
cleanup() {
  if [[ -n "${api_pid}" ]] && kill -0 "${api_pid}" 2>/dev/null; then
    kill "${api_pid}" 2>/dev/null || true
    wait "${api_pid}" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

.venv/bin/python -m uvicorn server.app:app --reload --reload-dir engine --reload-dir server --port 8000 &
api_pid=$!

echo "Starting the Python server on http://127.0.0.1:8000"
ready=0
for _ in $(seq 1 50); do
  if curl -sf -o /dev/null "http://127.0.0.1:8000/api/health"; then
    ready=1
    break
  fi
  if ! kill -0 "${api_pid}" 2>/dev/null; then
    echo "The Python server exited before it was ready." >&2
    api_pid=""
    exit 1
  fi
  sleep 0.2
done

if [[ "${ready}" -ne 1 ]]; then
  echo "The Python server did not answer on port 8000." >&2
  exit 1
fi

echo "Python server is up. Board: http://127.0.0.1:5173"
cd "$ROOT/web"
npm run dev

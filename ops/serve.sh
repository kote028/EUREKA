#!/bin/bash
set -eu
set -a
source .env
set +a
.venv/bin/uvicorn eureka.api:app --host 127.0.0.1 --port 8000 --no-access-log &
api=$!
(cd web && exec node node_modules/next/dist/bin/next start --hostname 127.0.0.1) &
ui=$!
trap 'kill "$api" "$ui" 2>/dev/null || true' EXIT
if [[ "${1:-}" = "--check" ]]; then
 for i in {1..30}; do
  if curl -fs http://127.0.0.1:8000/openapi.json >/dev/null; then break; fi
  sleep 1
 done
 (cd web && npm test)
fi
wait -n "$api" "$ui"

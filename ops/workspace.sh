#!/bin/bash
set -eu
source ops/profile.sh
if ! test -f state/expanded.db; then .venv/bin/python -m ops.scale; fi
if ! test -f .env; then .venv/bin/python -m eureka.init; fi
if ! test -f web/.next/BUILD_ID; then (cd web && npm ci && npm run build); fi
exec ./ops/serve.sh "$@"

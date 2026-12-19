#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
source ops/profile.sh
set -a
source .env
set +a
export ENABLE_CORA=1
exec .venv/bin/python -m uvicorn eureka.deploy:app --host 127.0.0.1 --port 3000 --no-access-log --no-proxy-headers --limit-concurrency 32

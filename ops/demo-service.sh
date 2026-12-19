#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
source ops/profile.sh
export SHARED_DEMO=1 ENABLE_CORA=0 EUREKA_STATE=state/share DATABASE_URL=sqlite:///state/share/metadata.db
mkdir -p "$EUREKA_STATE"
if ! test -f state/share/access.env; then
 .venv/bin/python - <<'PY'
import secrets
with open("state/share/access.env","x") as f:
 for role in ['EDITOR','READER']:print(role+'_KEY='+secrets.token_hex(24),file=f)
PY
fi
set -a
source state/share/access.env
set +a
exec .venv/bin/python -m uvicorn eureka.deploy:app --host 127.0.0.1 --port 8791 --no-access-log --no-proxy-headers --limit-concurrency 16

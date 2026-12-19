#!/bin/bash
# Use a separate workspace for the temporary HTTPS preview.
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
mkdir -p state/share
client="${CLOUDFLARED_BIN:-$PWD/state/bin/cloudflared}"
test -x "$client" || { echo "Install cloudflared and set CLOUDFLARED_BIN."; exit 1; }
./ops/demo-service.sh >state/share/api.log 2>&1 &
app=$!
trap 'kill "$app" "${tunnel:-}" 2>/dev/null || true' EXIT
for i in {1..180}; do
 kill -0 "$app"
 if curl -fs http://127.0.0.1:8791/healthz >/dev/null; then break;fi
 sleep 1
done
kill -0 "$app"
test "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8791/api/workspace)" = 401
test "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8791/api/docs)" = 404
"$client" tunnel --no-autoupdate --protocol http2 --url http://127.0.0.1:8791 >state/share/tunnel.log 2>&1 &
tunnel=$!
wait -n "$app" "$tunnel"

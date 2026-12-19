#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../web"
if ! test -x node_modules/.bin/next; then npm ci; fi
NEXT_TELEMETRY_DISABLED=1 NEXT_PUBLIC_API=/api EUREKA_BUNDLE=1 npm run build
test -f bundle/index.html

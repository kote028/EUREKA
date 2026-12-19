#!/bin/bash
set -eu
python3 -m http.server 18103 --bind 127.0.0.1 --directory docs >/dev/null 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
sleep 1
node web/atlas-check.js http://127.0.0.1:18103/

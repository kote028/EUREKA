#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
test -f web/bundle/index.html || ./ops/bundle.sh
test -f .env || .venv/bin/python -m eureka.init
folder="$HOME/.config/systemd/user"
mkdir -p "$folder"
target="$folder/eureka.service"
if [[ -f "$target" ]] && ! grep -q '^# EUREKA managed unit' "$target"; then echo "Unrelated unit already exists" >&2;exit 1;fi
cat > "$target" <<UNIT
# EUREKA managed unit
[Unit]
Description=EUREKA private research workspace

[Service]
WorkingDirectory=$PWD
ExecStart=$PWD/ops/local-service.sh
Restart=on-failure
RestartSec=5
TimeoutStopSec=30
UMask=0077
NoNewPrivileges=true
MemoryMax=5G
TasksMax=256

[Install]
WantedBy=default.target
UNIT
systemctl --user daemon-reload
systemctl --user enable eureka.service
systemctl --user restart eureka.service
for i in {1..180}; do
 if curl -fsS http://127.0.0.1:3000/healthz 2>/dev/null; then exit 0; fi
 sleep 1
done
systemctl --user status eureka.service --no-pager
exit 1

#!/bin/bash
# Fresh Linux CPU checkout, run from project root.
set -eu
if ! test -x .venv/bin/python; then uv venv --python 3.12; fi
uv pip install -r requirements.txt
uv pip install 'torch==2.10.0+cpu' --index-url https://download.pytorch.org/whl/cpu
uv pip install -r requirements-ml.txt -r requirements-neural.txt
uv pip check
./ops/assets.sh
source ops/profile.sh
.venv/bin/python -m ops.scale
(cd web && npm ci && npm run build)
if ! test -f .env; then .venv/bin/python -m eureka.init; fi

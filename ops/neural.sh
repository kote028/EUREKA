#!/bin/bash
set -eu
export HF_HUB_OFFLINE=1 OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
.venv/bin/python -m eureka.science
.venv/bin/python -m ops.neural

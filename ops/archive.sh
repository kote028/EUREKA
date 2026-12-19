#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p state/ogb
(
 cd state/ogb
 for asset in nodeproppred/arxiv.zip misc/ogbn_arxiv/titleabs.tsv.gz; do
   name="${asset##*/}"
   if ! test -f "$name"; then
     curl -fsSL --retry 3 -C - "https://snap.stanford.edu/ogb/data/$asset" -o "$name.part"
     mv "$name.part" "$name"
   fi
 done
 sha256sum -c ../../ops/archive.sha256
)
.venv/bin/python -m ops.archive

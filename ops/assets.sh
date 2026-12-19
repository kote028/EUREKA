#!/bin/bash
# Fetch public evaluation inputs to ignored directories. Existing files must match.
set -eu
mkdir -p state/cora state/services
fetch(){
 if [ ! -f "$2" ]; then
  curl -fsSL --retry 3 "$1" -o "$2.part"
  mv "$2.part" "$2"
 fi
}
if [[ "${1:-}" == "services" ]]; then
 fetch https://dist.neo4j.org/neo4j-community-5.26.12-unix.tar.gz state/services/graph.tgz
 fetch https://github.com/qdrant/qdrant/releases/download/v1.15.4/qdrant-x86_64-unknown-linux-musl.tar.gz state/services/qdrant.tgz
 fetch 'https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.13.1%2B2/OpenJDK21U-jre_x64_linux_hotspot_21.0.13.1_2.tar.gz' state/services/jre.tgz
 sha256sum -c ops/services.sha256
else
 fetch 'https://huggingface.co/datasets/zj88zj/SCIERC/resolve/12d862d8ca8a4bf002ced41da993d07b25e36b2d/test.json' state/scierc-test.json
 for file in cora.content cora.cites; do
  fetch "https://raw.githubusercontent.com/tkipf/pygcn/master/data/cora/$file" "state/cora/$file"
 done
 sha256sum -c ops/benchmarks.sha256
 .venv/bin/python ops/models.py
fi

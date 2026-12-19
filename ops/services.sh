#!/bin/bash
# Start private integration services from local release archives.
set -eu
sha256sum -c ops/services.sha256
export GRAPH_PASSWORD=$(.venv/bin/python -c "import secrets; print(secrets.token_hex(24))")
root=$(mktemp -d "$PWD/state/services/run.XXXXXX")
mkdir -p "$root"/{java,neo}
tar xzf state/services/jre.tgz -C "$root/java" --strip-components=1
tar xzf state/services/graph.tgz -C "$root/neo" --strip-components=1
tar xzf state/services/qdrant.tgz -C "$root"
export JAVA_HOME="$root/java"
export PATH="$JAVA_HOME/bin:$PATH"
cat > "$root/neo/conf/neo4j.conf" <<'CONF'
server.default_listen_address=127.0.0.1
server.bolt.enabled=true
server.bolt.listen_address=127.0.0.1:17687
server.http.enabled=false
server.https.enabled=false
server.memory.heap.initial_size=256m
server.memory.heap.max_size=512m
server.memory.pagecache.size=128m
dbms.usage_report.enabled=false
CONF
"$root/neo/bin/neo4j-admin" dbms set-initial-password "$GRAPH_PASSWORD"
"$root/neo/bin/neo4j" console >"$root/graph.log" 2>&1 &
graph=$!
(cd "$root" && QDRANT__SERVICE__HOST=127.0.0.1 QDRANT__SERVICE__HTTP_PORT=16333 QDRANT__SERVICE__GRPC_PORT=16334 exec ./qdrant --disable-telemetry >qdrant.log 2>&1) &
vector=$!
trap 'kill "$graph" "$vector" 2>/dev/null || true' EXIT
for i in {1..90}; do
 if curl -fs http://127.0.0.1:16333/readyz >/dev/null && (echo >/dev/tcp/127.0.0.1/17687) 2>/dev/null; then break;fi
 sleep 1
done
.venv/bin/python -m ops.projections

#!/bin/bash
# Ephemeral socket-only services for integration tests.
set -eu
root=$(mktemp -d /tmp/eureka-services.XXXXXXXX)
export DATABASE_URL="postgresql+psycopg:///postgres?host=$root"
export REDIS_URL="unix://$root/redis.sock"
initdb -D "$root/data" -A trust --locale=C -E UTF8 > "$root/init.log"
pg_ctl -D "$root/data" -o "-k $root -h ''" -l "$root/pg.log" start
redis-server --port 0 --unixsocket "$root/redis.sock" --save "" --dir "$root" > "$root/cache.log" &
cache=$!
trap 'kill "$cache"; pg_ctl -D "$root/data" stop; echo "Test data in $root"' EXIT
.venv/bin/python -m ops.storage

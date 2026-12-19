# 50,000-paper scale study

## Plan and acceptance criteria

1. Build a reproducible subset of [ogbn-arxiv](https://ogb.stanford.edu/docs/nodeprop/#ogbn-arxiv), provided by Stanford OGB from Microsoft Academic Graph under [ODC-BY](https://opendatacommons.org/licenses/by/1-0/). Require exactly 50,000 distinct MAG IDs and normalized titles, publication years, no dangling citations and a successful integrity check. Keep titles only and record both source digests.
2. Serve authenticated paginated BM25 and directed citation queries separately from neural retrieval. Check empty searches, literal input, both directions, page boundaries and unauthorized requests. Require a successful dashboard navigation test.
3. Measure real HTTP throughput, errors and p50/p95 under eight clients. Verify readiness, restart and restoration on a single host. Document untested container and availability assumptions.

## Results

The [build](../results/archive.json) took 2.94 s after download on the development machine. The SQLite file was 14,663,680 bytes. A deterministic ranking by SHA-256 of decimal MAG IDs selects 50,000 unique normalized titles dated 1900–2020. We exclude self-links, duplicate pairs and references outside this subset. The resulting 104,085 edges describe an induced subgraph. Missing edges and low citation counts cannot establish novelty. There is no full-text or neural indexing in this archive. The separate 1,200-paper workspace continues to supply recommendations and proposals.

The [HTTP run](../results/archive-http.json) on a 12-thread, 15 GiB Linux host used eight asynchronous clients, each issuing 15 title queries and 15 related citation queries on loopback. It completed 240 requests in 1.03 s with zero errors, 232.1 requests/s, p50 30.9 ms and p95 57.7 ms. This short warm run measures repeated lexical queries, page offsets 0–40 and one-hop lookups. It cannot predict sustained internet throughput, relevance, cold starts or neural latency. Both archive directions use indexes. Local checks passed with 37 Python tests and three browser tests. The first build failed on an unsupported streaming tar seek operation. Reading the gzip tar with seek support fixed it.

## Run locally

Use the README setup to create a Python 3.12 virtual environment and private keys. Run these commands from the root before starting the workspace. Rebuild the UI for an existing installation.

```bash
./ops/archive.sh
./ops/bundle.sh
./ops/install-local.sh
```

The installer requires the neural assets and user systemd. Alternatively use the lightweight README launch with the rebuilt Next.js UI. Sign in and choose **Archive**. Queries use SQLite FTS5 BM25 and up to twelve terms joined with AND. Pagination limits each response to 20 records. IDs are MAG paper IDs. The archive is enabled only for services with the database mounted. Do not upload the source archives, credentials or database to Pages.

To repeat the test on a private loopback service with spare rate-limit capacity, run the following commands. Keep terminal output containing keys private.

```bash
set -a
source .env
set +a
.venv/bin/python -m ops.archive_load
(cd web && REQUIRE_ARCHIVE=1 npm test)
```

## Single-host container profile

After creating .env and running ./ops/archive.sh, use Docker Compose v2 on a host with port 8300 free.

```bash
docker compose -f compose.production.yaml up --build --wait --wait-timeout 180
curl -fsS http://127.0.0.1:8300/healthz
```

This profile serves the bundled UI and API together using the lightweight encoder for the main corpus. It binds to loopback and uses a single process for the durable job queue. The runtime has a read-only root filesystem, a read-only archive mount, a persistent workspace volume, resource limits and a restart policy. Readiness checks the archive count and a sample search. A failed health check requires operator intervention if the process stays alive. Review authenticated /api/metrics and rotate state/audit.jsonl separately from container logs. Keep the service private until a TLS gateway, individual identities, off-host backups and monitoring are configured. This is a single failure domain. Docker was unavailable on the development host. The Archive deployment workflow builds and exercises the container in CI.

## Restore drill

The archive is immutable after publication. Copy only a trusted snapshot. Verify a restore to a separate destination before replacing the active file. These commands passed locally with identical SHA-256 values.

```bash
.venv/bin/python -m ops.archive_copy state/ogb/archive.db state/backups/archive.db
.venv/bin/python -m ops.archive_copy state/backups/archive.db state/restore-check/archive.db
cmp state/ogb/archive.db state/restore-check/archive.db
```

For recovery, use state/ogb/archive.db as the restore target. Recreate the container after replacement to refresh its bind mount. The drill covers the archive only. Protect the independent mutable workspace volume with separate backups during a maintenance stop. Local copies do not protect against disk loss.

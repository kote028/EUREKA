# HTTP contract

[Swagger](http://127.0.0.1:8000/docs) and [OpenAPI](http://127.0.0.1:8000/openapi.json) are available on a running server. The API uses Authorization with a Bearer key. Example with an exported reader key follows.

```bash
curl -H "Authorization: Bearer $READER_KEY" --get --data-urlencode "q=traffic forecasting" http://127.0.0.1:8000/search
```

|Method and path|Access|Meaning|
|---|---|---|
|GET /workspace|Reader|Current graph, leads, diagnostics and frozen training results|
|GET /papers/{pid}|Reader|Paper metadata and outgoing evidence|
|GET /search?q=attention&mode=hybrid|Reader|Up to 25 ranked titles with sources. Other modes are bm25, vector and fusion|
|POST /verify|Reader|Claim body with paper, excerpt, method, baseline, metric, dataset, protocol and direction. Optional hypothesis query for configured NLI|
|POST /runs?candidate=0|Editor|Start the indexed lead, return state and thread UUID at the approval gate|
|GET /runs/{uuid}|Reader|Read checkpoint|
|POST /runs/{uuid}?approve=true|Editor|Approve report export. False closes without export|
|GET /runs/{uuid}/report|Reader|Plain text attachment after approval|
|POST /runs/{uuid}/results|Editor|Submit baseline and variant maps keyed by planned seed, with finite numerical values|
|GET /ontology|Reader|Turtle and class names|
|POST /ontology?approve=false|Editor|Preview name and parent. Repeat with approval to persist|
|GET /metrics|Reader|Prometheus histogram and process metrics|

Reader and editor are shared workspace roles. Each has a local 600 requests per minute budget. Request IDs appear in the X-Request-ID header and state/audit.jsonl. Limit request bodies to 32,000 bytes. Keep services on loopback. Keys have no expiration or individual user identity. Access logs may include query strings. Never place confidential data in search prompts. The UI renders source text as text. No retrieved instruction is passed to a shell or an autonomous language model.

## Graph queries

The Neo4j driver in eureka/graph.py performs typed MERGE operations scoped to snapshot version. With read-only access, bind the full version string in the following query.

```cypher
MATCH (p:Entity {version: $version})-[:CITES]->(q:Entity)
RETURN q.label, count(p) AS incoming ORDER BY incoming DESC LIMIT 10
```

Use the local RDFLib SPARQL example in eureka/project.py. Arbitrary network query endpoints are intentionally absent from the browser API.

## Release 0.2 additions

|Method and path|Access|Meaning|
|---|---|---|
|POST /jobs?candidate=0|Editor|Submit to a bounded SQLite queue with one worker per state directory and restart recovery for the same graph version and return a thread ID. Poll GET /runs/{uuid} for job status, search calls, history and pending approval.|
|POST /runs/{uuid}/reviews|Editor|Save reviewer code, novelty, evidence and testability ratings from 1 through 5, plus a rationale of at least ten characters. Reusing a code replaces its previous rating.|
|GET /reviews|Reader|Read stored assessments. A code is self-reported and cannot authenticate a reviewer.|
|POST /runs/{uuid}/execute?approve_execution=true|Editor|Requires approved report, explicit new approval, ENABLE_CORA=1 and the exact allowlisted plan. One run at a time. Failure never selects a host execution fallback.|

Choose an approved thread with plan.execution equal to cora-v1 to run the fixed Cora comparison. Neural profile configuration is in ops/profile.sh. The NLI label describes the supplied excerpt and hypothesis only. A located excerpt does not establish the scientific conclusion.

## Optional archive

Authenticated GET `/archive?q=graph&offset=0` returns up to 20 title records and a Boolean `more`. Add `paper=ID&direction=references` or `direction=citations` to traverse outgoing or incoming links. A missing snapshot returns 503. The `archive` field on `/workspace` contains counts and provenance when enabled. Prefix API routes with /api for the bundled service.

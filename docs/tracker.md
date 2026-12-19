# Release 0.2 status

**Verified locally, 20 December 2026.** 35 Python tests passed in 5.74 seconds with 436 warnings. The production Next.js build and both Chromium workflows passed. The updated evidence inspector, search, queued agents, human report gate, export, reader citation check and Cora results view were exercised. The current acceptance record below supersedes the historical pilot notes.

|Phase|Evidence|Remaining work|
|---|---|---|
|1|Monorepo, scripts, reproducible local checks, Compose and CI definitions|Run hosted CI and container deployment|
|2|1,000 arXiv metadata records, Crossref paging, transactional resume and content preservation|OpenAlex 401, Semantic Scholar throttling, cross-provider identity reconciliation|
|3|SciBERT extraction, SPECTER2 vectors and 100-document external test|59.4% typed F1. Improve resolution and evaluate relation extraction|
|4|Versioned OWL, SHACL and previewable class extensions|Separate reviewers and semantic migration checks|
|5|Neo4j projection and replay, Cypher search, RDF export and SPARQL|Atomic distributed releases and restore drills|
|6|Small OWL RL tests, disjointness rejection and expanded SHACL validation|Large closure performance and broader inconsistency checks|
|7|Measured dense, lexical, hybrid and reranked retrieval|Independent relevance judgments and richer grounded synthesis|
|8|12 trained checkpoints, three seeds, reproducible comparative study|Only eight temporal test positives|
|9|35 ranked coverage leads in expanded profile|Field normalization, external novelty and calibration|
|10|Proposals with evidence links and scoring. Human rating form and storage|No independent reviews collected|
|11|Eight LangGraph nodes, bounded adaptive tool queries, checkpoints, durable local queue with same-snapshot recovery, progress and approvals|Distributed scheduling, multi-worker recovery and unrestricted research planning|
|12|Exact attribution, live NLI, context-sensitive contradiction fixtures|Only nine authored NLI pairs. No independent citation benchmark|
|13|Controlled Cora execution with MLflow and approval checks|One fixed protocol only. No general-purpose execution|
|14|Two private browser workflows, key-free atlas browser test and production build|Large-graph pagination and extended accessibility testing|
|15|Local shared-role controls, audit, load testing, real service checks|Production identity, complete stack deployment and 100k scale test|

See [acceptance plan](continuation.md), [measurements and failures](integration-report.md) and [earlier pilot study](paper.md).

# Original pilot acceptance checks

1. Package import and six-service YAML parse passed (system Python). Docker unavailable.
2. Replay test passed with OpenAlex sample. Other providers and paging unverified. Manual year watermark only.
3. Plural acronym failure fixed and two tests passed. Rule baseline only tested. Neural inference needs external checkpoints.
4. Three tests passed including SHACL rejection. Class expansion requires review.
5. Real citation traversal and snapshot passed. Neo4j projection untested.
6. OWL RL hierarchy and disjointness passed. Closure returned separately. Other OWL inconsistencies need further checks.
7. Four retrieval paths returned attributable titles and unknown query abstained. Local LSA used. Reranker and remote index untested.
8. CPU training passed for three seeds per learned model. Checked cutoff isolation and checkpoint reload. See results/links.json.
9. Candidate evidence and coverage checks passed. Domain templates only. Ranking uncalibrated.
10. All generated plans name the proposed outcome. Scoring tested. No human ratings.
11. Eight deterministic LangGraph nodes passed checkpoint restart, approval and rejection. Fixed routing and bounded steps. No autonomous tool selection.
12. Opposite directions, protocol mismatch and wrong source passed on authored examples. No abstracts in pilot. Neural entailment untested.
13. Protocol export and approved paired results passed. MLflow forwarding untested. No arbitrary execution, sandbox or external comparisons.
14. Next production build and Chromium Playwright workflow passed against live local API. Browser covered graph, citation view, retrieval, review and export.
15. 21 Python tests passed in 5.02 s, 436 warnings, including RDFLib deprecations. One Chromium workflow passed. Live HTTP probe passed 160 requests. No Docker, external production services or scale test. See results/notes.md.

## Subsequent checks and remaining work
Provider parsing fixtures passed for all four APIs. OpenAlex was the only live source fetched. Rights-cleared local text import and preservation passed. Whole-sample SHACL validation passed. SPARQL found 43 incoming citations to W2907492528. Embedded Qdrant passed. Exact attribution on ten authored examples scored F1 0.8. The first sandboxed TestClient attempt stalled. Rerunning with normal socket access succeeded. TypeScript passed after formatting. Compose YAML parsed with eight services. No deployment or cloud resources created.

Every phase has a pilot implementation. None of the scientific quality or scale targets is certified. Priority order for further work follows.

1. Freeze source snapshots by observation date. Add resumable provider cursors, global quotas and tombstones. Resolve DOI-less versions and author identifiers. Audit rights separately by provider.
2. Validate model downloads and pin model revisions. Integrate a fine-tuned scientific span model into extraction, preserve sentence offsets and train relation and polarity classifiers. Evaluate on independent annotations. Add double-blind hypothesis scoring and adjudication.
3. Exercise PostgreSQL, Neo4j, Redis and Qdrant over the network. Move bulk work out of startup. Add a versioned release manifest, batched graph readers, isolated workers, backup tests and authenticated deployment behind TLS.
4. Obtain enough timestamped positives for rolling-window evaluation. Add discipline mappings, calibration and field-normalized trend signals. Compare independently reviewed cases across methods.
5. Verify sandbox boundaries before experimental execution. Add multi-user identity, distinct author and reviewer permissions, external trace storage, audit retention controls and release promotion gates. Run a staged 1k, 10k and 100k ingestion and recovery study. Measure usable entities independently from raw mention counts.
A second training pass reproduced every metric in all 14 baseline and seeded rows. Each of the 12 learned checkpoints reloaded and scored all 595 candidate pairs.

## Deployment update, 20 December 2026

A single-origin bundle is served by a per-user systemd service on loopback at login. Both Chromium checks passed on that instance. An isolated transient preview registered with Cloudflare Quick Tunnels. HTTPS probes returned 200 for the dashboard and readiness, 401 for the workspace without authorization, and 404 for API documentation and .env. A local request to the preview origin verified 1,200 papers, reader access and disabled execution. No keys were sent in the external probe. The online preview requires the host to stay awake and signed in. It is unsuitable for permanent hosting. See [deployment instructions](deploy.md).

## Public release checks

The local public atlas test passed, as did both authenticated browser workflows after rebuilding the static Next.js bundle. The first hosted browser test timed out while Pages was building. After deployment the live test passed search, topic filtering, reset and proposal inspection with no private API or authorization requests. GitHub Pages serves a frozen collection. The local Python service is required to run the agents or approve experiments.

## Scale follow-up

The [archive study](archive.md) verifies a separate 50,000-title citation index, 104,085 directed links, a local recovery drill and HTTP measurements. The neural workspace remains at 1,200 papers. The 100,000-paper target, distributed availability and production identity management remain open.

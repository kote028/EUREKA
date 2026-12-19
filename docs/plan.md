# EUREKA engineering contract

Start with a bounded sample of public CS bibliographic records. Preserve stable IDs, publication dates, source URLs and retrieval time. Use title metadata for redistribution. Use separately labelled, authored fixtures for controlled condition tests. Hold out future years for forecasting. Expand to independently annotated SciERC, SciFact and reviewer panels after rights checks. Never interpret coverage as world knowledge.

```mermaid
flowchart LR
 sources --> adapters --> records[(Postgres or SQLite)]
 records --> extraction --> RDF --> SHACL --> closure
 extraction --> graph[(Neo4j)]
 extraction --> vectors[(Qdrant)]
 records --> BM25
 graph --> fusion
 vectors --> fusion
 BM25 --> fusion --> agents --> approval --> report
 dashboard --> API --> agents
 graph --> temporalTraining --> candidates --> agents
```

Canonical documents are the recovery boundary. Rebuild derived indexes by snapshot. Start with one process, then partition ingestion by source and use immutable releases for read replicas. Keep reviewer writes separate from harvested assertions. OWL classes distinguish works, people, observations and concepts. Reify assertions with provenance. Keep model predictions out of logical entailment.

## Ordered plan and minimum checks
1. Scaffold containers, dependencies and CI. Parse configuration and import package.
2. Normalize four APIs, bound requests and persist documents. Replay imports without increasing count.
3. Extract typed spans and aliases. Score labelled examples and inspect misses.
4. Define versioned OWL hierarchy and shapes. Reject malformed papers.
5. Project citations and concepts. Traverse a real edge and persist a snapshot.
6. Materialize OWL RL. Check inheritance and reject inconsistent types.
7. Fuse three retrieval channels. Verify traceable results and compare shared queries.
8. Train temporal predictors. Assert cutoff isolation and record seeded ranks and checkpoints.
9. Rank low coverage pairs. Require evidence on both sides and disclose uncertainty.
10. Build scored proposals. Require falsifiable outcome, controls and limitations.
11. Coordinate eight nodes. Interrupt before approval and test resume.
12. Compare claims. Separate condition mismatch from directional disagreement.
13. Emit experiment configuration and report. Verify reproducibility fields.
14. Connect Next workspace. Typecheck and exercise a browser workflow.
15. Enforce access limits, audit and measure. Run suite, load probe and document failures.

Acceptance here is incremental. Full release also requires live provider and service integration tests, independent scientific benchmarks, reviewer approval, sandbox isolation tests and measured scaling to the requested workload.

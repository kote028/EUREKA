# EUREKA 0.2 integration study

20 December 2026 • Local CPU release

## Findings

The neural profile successfully indexed 1,200 papers. It combines 200 citation-rich OpenAlex records and 1,000 recent arXiv metadata records collected separately. The resulting 8,720 nodes and 11,191 edges include name-based author identities, normalized concepts and paper-to-term observations. Thirty-five candidates met the configured screening rules. None is an established discovery. The added records lack reference lists, which limits citation-based comparisons. See [expanded results](../results/expanded.json) and [data selection](../data/README.md).

|Study|Observation|Interpretation|
|---|---|---|
|[SciERC](../results/scierc.json)|100 documents, 551 sentences, 1,685 annotated entities. Exact typed precision 56.9%, recall 62.1%, F1 59.4%|Below 85%. Method F1 was 69.1%. OtherScientificTerm F1 was 51.2%.|
|Coreference|Pairwise F1 36.6% using gold mentions|Case-folded exact strings miss most coreferent pairs. Gold boundaries isolate the matching component.|
|[SPECTER2](../results/neural.json)|200 × 768 vectors. Recall@5 0.938 for dense search and 1.0 for hybrid|The same eight pilot queries were used. Prompt selection and sparse labels favor title overlap.|
|[Reranking](../results/neural.json)|nDCG@5 improved from 0.940 to 0.967. BM25 scored 0.978|Cross-encoding helped graph fusion. No measured advantage over BM25 on this small set.|
|[NLI](../data/inference.json)|7 of 9 authored statements classified correctly|The model missed a numeric paraphrase and inferred precision from recall. This is a smoke test. Claim-level citation accuracy remains unestablished.|
|[Cora](../results/cora.json)|GCN mean 75.93%, GAT mean 72.20%. GAT was lower on all three seeds|The proposed improvement failed in this controlled setup. This result does not generalize to every architecture, split or optimization schedule.|

## Methods and limitations

The [SciBERT checkpoint](https://huggingface.co/huyakaz/scibert-ner-scierc) was evaluated on a [public SciERC test split](https://huggingface.co/datasets/zj88zj/SCIERC). See [revision manifest](../ops/models.json) and [input digests](../ops/benchmarks.sha256). Evaluation maps first wordpieces to BIO tags per sentence, repairs orphan I tags as span starts and requires an exact document, boundary and type match. Upstream model training overlap was not independently audited. Graph ingestion applies an additional 0.60 minimum token confidence, excludes generic mentions and combines the results with a dictionary. The SciERC number measures the checkpoint decoder only. Model confidence values have no calibration guarantee.

[Adapter weights](https://huggingface.co/allenai/specter2) were loaded on the [base encoder](https://huggingface.co/allenai/specter2_base). The adapters library printed an inactive-adapter warning during initialization. The active stack was checked before inference. Disabling the adapter changed the same input's output, with a measured maximum absolute difference of 1.0633. Query strings use the same encoder as titles. The [reranker](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L2-v2) scores up to 30 fused candidates. The [NLI model](https://huggingface.co/cross-encoder/nli-MiniLM2-L6-H768) is general purpose. Exact excerpt attribution precedes optional entailment scoring in the verifier.

Cora used the [pygcn data files](https://github.com/tkipf/pygcn/tree/master/data/cora), with features normalized by row and an undirected transductive graph. The fixed seed 2026 selected 20 training nodes per class, 500 validation and 1,000 test nodes. Both two-layer networks trained for 100 epochs, with 16 hidden channels, dropout 0.5 and Adam at 0.01. The minimum validation loss determined checkpoint selection. Seeds 7, 19 and 43 vary initialization and dropout. The single-head GAT has extra attention parameters. The shared split makes the three runs dependent. The worker was run as a controlled integration test and verified through MLflow's local file backend. It does not represent an external review or approval.

## Performance and storage

A cold feature build and gap ranking took 119.1 seconds in the local CPU process, excluding the download and metadata import. Peak process RSS was 1,549,212 KiB. The [HTTP benchmark](../results/neural-http.json) used four concurrent clients, warmed models, 80 distinct title prefixes and an identical replay. First-pass P50/P95 was 251.7/310.6 ms at 13.9 requests/s. Replay P50/P95 was 10.3/12.9 ms at 339.6 requests/s. The application used local vector and graph reads for this measurement. No inference about a 100,000-paper service follows from it.

[PostgreSQL and Redis](../results/storage.json) passed replay and retrieval checks on private Unix sockets. [Neo4j and Qdrant](../results/projections.json) passed projection, count and query-parity checks on loopback. Each integration exercised the original 200-paper corpus. The second run paired Qdrant 1.15.4 with client 1.15.1 after a version warning. The expanded graph passed SHACL validation and the [SPARQL query](../eureka/project.py) returned the lead work W2907492528 with 43 incoming citations. These were separate integration runs. No whole-stack Docker deployment was performed.

## Failures and residual risks

- [Provider probes](../results/providers.json) retrieved 40 works each from Crossref and arXiv. OpenAlex committed one 20-record page before HTTP 401. Semantic Scholar exhausted its retry budget. A separate ten-page arXiv run provided [1,000 records](../results/scale-ingest.json). Resumability is tested, but provider cursor expiry and deletion reconciliation need operations support.
- The initial Cora host failed TLS verification. The fallback retrieved plain text from the pygcn repository. Sandbox startup exposed a missing runtime symlink and missing USER environment variable. Both were fixed. The worker accepts only the reviewed fixed protocol, verifies inputs, isolates namespaces and limits resource use. It has not been audited for hostile arbitrary workloads.
- Most indexed papers contain only titles. Neither null contradiction results nor low coverage demonstrates agreement or novelty. The proposal generator uses a restricted method/task catalog. Human evaluation forms exist, but no human scores have been collected.
- Docker, production deployment, multi-tenant access, failover, distributed indexing, prospective evaluation and the target scale remain unverified. See [phase log](tracker.md).

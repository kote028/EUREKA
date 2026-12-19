# Integration milestones
1. Neural NLP and evaluation. Load pinned checkpoints locally, run typed span extraction on an external test split, evaluate reranked retrieval on the shared prompts, and exercise a three-way NLI classifier.
2. Ingestion and persistence. Resume provider pages, test idempotent writes with PostgreSQL and a Redis round trip. Run the graph and vector projections against real servers where possible.
3. Experiment safety. Require a separate decision for a fixed executable benchmark. Verify denied runs, network isolation, bounded resources and tracked output.
4. Research review. Connect evidence screening, human evaluation and monitoring to the dashboard. Validate with API and browser tests. Retain unknown outcomes as unknown.

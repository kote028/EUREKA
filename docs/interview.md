# Interview guide

## Five-minute walkthrough

1. Search for traffic forecasting. Compare keyword and hybrid rank order. Explain what the returned title actually supports.
2. Open a paper. Switch from concepts to citations. Point out the two-hop rendering cap and how incoming edges affect PageRank.
3. Open Research gaps. Inspect both sets of papers and any joint mention. Describe what a title-only index could miss.
4. Start an agent run. Inspect the experiment design. Decline one report and approve another. Explain the checkpoint boundary.
5. Show the experiment table and the validation-to-test reversal for GAT. Discuss why deployment should retain heuristic controls.

## Decisions worth defending

**Why maintain SQL, RDF and a property graph?** SQL keeps normalized source variants. RDF expresses class semantics and portable constraints. Neo4j provides an optional indexed traversal projection. Multiple stores create consistency risk. A release manifest and atomic read-version switch would reduce it. The pilot serves a local snapshot.

**What counts as evidence?** A paper title supports a mention. It rarely establishes an effect. A rule-derived class follows from ontology axioms. A predicted link is a score under a model. Mixing these can turn speculation into apparent fact.

**Why is an absent edge insufficient?** Sampling, unresolved aliases and incomplete abstracts all hide true relationships. Inspect coverage, citation bridges, community separation and counterexamples. Ask reviewers to search outside the index.

**How does evaluation avoid temporal leakage?** The training graph, eligible endpoints and observed positives use years through 2020. Unknown future positives remain eligible training negatives. The acquisition filter still depends on later citation counts. Rebuild the source population from time-stamped snapshots to address that bias.

**What did the ablation show?** Removing graph ranking improved nDCG on this small title task. Removing convolution produced comparable MRR. Both outcomes justify simpler controls and a larger replication. Seed variability cannot estimate population uncertainty from eight events.

**What breaks at 100,000 works?** Full-text vectorization, in-memory closure, pair enumeration and whole-workspace JSON become expensive. Partition graph projections, page neighborhoods, batch embeddings, precompute analytics and use sampled candidate generation with an audited recall estimate.

**How do you contain malicious documents?** Restrict ingestion to known adapters, parse XML defensively, treat excerpts as data, constrain typed operations, enforce review and avoid executing generated instructions. Shared keys, local logs and a single process limit the current trust boundary.

**How would you validate human usefulness?** Blind the candidate source, randomize presentation, predefine scoring rubrics and solicit independent domain ratings. Track contradictions discovered during review, disagreement and time spent per accepted proposal.

## Follow-up results

**Did neural retrieval win?** On eight title-oriented queries BM25 reached 0.978 nDCG@5. Reranking raised neural hybrid performance from 0.940 to 0.967. This calls for more varied, independently judged queries.

**How did scientific extraction perform?** Exact typed-span F1 was 59.4% on 100 SciERC test documents. Explain why the simpler authored-name test used in the pilot gave a more optimistic result. Discuss first-subword decoding, generic terms and upstream training overlap.

**How did the experiment test the proposal?** A fixed Cora worker ran a paired comparison in isolated namespaces and checked MLflow completion. GAT averaged 3.73 percentage points below GCN on one fixed split. Parameter counts differed slightly. Three seeds describe variability over initialization and dropout.

# Do message-passing models improve temporal co-mention forecasts in a small scientific corpus?

**EUREKA engineering study · December 2026 · Pilot technical report**

## Abstract

We constructed a provenance-bearing graph from 200 OpenAlex titles and references and asked whether learned encoders rank future concept co-mentions more accurately than local topology. A 2020 cutoff yielded 35 eligible terms, 82 training links and eight first links in the final test horizon. Common neighbors achieved test mean reciprocal rank (MRR) 0.144. GraphSAGE averaged 0.133 over three seeds. In a separate retrieval exercise, adding a graph ranking to keyword and vector fusion reduced first-hit MRR on eight title-oriented queries. The evidence supports keeping simple baselines in this workflow. Sample selection and small denominators preclude conclusions about the relative merits of graph learning in general.

## 1. Study design

The [frozen corpus](../data/README.md) selects highly cited works matching graph neural networks in the title. Included publication years span 2018–24. We retained reference IDs even when targets were outside the sample. The local network contains 683 directed citations among 200 papers. The heterogeneous graph also contains author strings and normalized terms, producing 1,096 nodes and 2,178 edges. Name collisions can merge different authors.

The knowledge layer annotates document relations with source, extraction time, evidence and a heuristic confidence. OWL RL derivations are kept separate. SHACL constrains paper metadata and reified evidence. These integrity checks cannot determine whether an article's conclusions are true.

## 2. Forecasting experiment

For terms u and v, the event time is the earliest publication year of a title containing both terms after alias resolution. We exclude five generic terms. Nodes must participate in a training pair. Validation uses first events during 2021. The test risk set excludes events known by the end of 2021. Model parameters remain frozen throughout both horizons. Negative training examples include all pairs without a training event. We do not inspect later labels to choose negative samples.

Common-neighbor count and degree product use only the training adjacency. DistMult learns 24-dimensional node and relation embeddings. GraphSAGE, GAT and RGCN add one message-passing layer to the same decoder family. The relational model uses endpoint-type categories. Weighted binary cross-entropy, Adam, 80 epochs and seeds 7, 19 and 43 were shared by learned models. [Exact protocol](../results/PROTOCOL.md) specifies ranks and tie handling. [Source](../eureka/train.py) includes the scorer and checkpoint loader.

## 3. Results

|Model|Validation MRR|Test MRR|Test Hits@10|Test AUROC|Test AP|
|---|---:|---:|---:|---:|---:|
|Common neighbors|0.252|0.144|0.375|0.570|0.022|
|Degree product|0.272|0.131|0.438|0.669|0.031|
|DistMult|0.154|0.143|0.188|0.387|0.015|
|GraphSAGE|0.195|0.133|0.292|0.439|0.016|
|GAT|0.314|0.125|0.292|0.403|0.018|
|RGCN|0.187|0.104|0.167|0.334|0.013|

Learned values are averages. The [full table](../results/links.md) reports sample standard deviations and additional ranks. GAT ranked highest on validation MRR and lost that advantage on test. The difference between GraphSAGE and common neighbors is smaller than GraphSAGE's between-seed SD of 0.033. Eight events are insufficient to resolve such a difference. Removing message passing left DistMult competitive on MRR. Different parameter counts and sparse neighborhoods limit the interpretation of this ablation.

## 4. Retrieval and verification

We computed BM25 ranks and 64-dimensional latent semantic vectors. Reciprocal rank fusion sums 1/(60 + rank) across matching channels. The third channel adds papers mentioning a query term and their cited papers. With the [same eight prompts](../data/queries.json), all four variants reached Recall@5 of 1.0. nDCG@5 was 0.978 for BM25, 0.982 for vectors, 0.976 for two-channel fusion and 0.929 for hybrid retrieval. These prompts were selected against known titles. Labels are incomplete. The response layer quotes titles with source URLs and makes no unsupported conclusions.

On eight authored extraction examples, normalized-name F1 was 0.919. The pairwise test had one eligible positive. On [ten authored attribution cases](../data/citations.json), an exact substring verifier reached precision 1.0, recall 0.667 and F1 0.8. Both paraphrases failed. This measures title matching only. No scientific NLI, independent NER benchmark or reviewer-based novelty evaluation was completed.

A four-client loopback run of 160 searches over eight repeated queries yielded 337 requests/s, P50 11.18 ms and P95 15.74 ms with caching. [HTTP measurements](../results/http.json) and [component timings](../results/local.json) cover different workloads. Peak RSS of the component benchmark was 203,700 KiB.

## 5. Limitations and next experiment

Present-day citation-based selection creates survivorship bias. The dictionary was developed with corpus visibility. Even though model features were time-filtered, neither the sample nor vocabulary design simulates a historically available database. A missing title mention can reflect terminology, selection or censorship by the time window. No candidate demonstrates novelty. Graph scores are uncalibrated and disabled by default.

A stronger test would register the term inventory in advance, use observation-dated metadata snapshots, hold out an entire research field and collect blinded expert reviews of top candidates and matched controls. Independent reviewers should separately grade topical fit, counterevidence, feasibility and testability. Report disagreement and adjudications. No reviewed outcomes exist for this pilot.

## Reproducibility

Run the [repository instructions](../README.md) and compare the input digest and seed-level metrics in [links.json](../results/links.json). The public work IDs and per-record URLs serve as the primary data references. This is an internal experimental report without peer review.

## Follow-up

The [20 December integration study](integration-report.md) adds a separate 1,200-record corpus, neural retrieval, SciERC evaluation, live service checks and a sandboxed Cora experiment. The temporal results above remain tied to the frozen original selection.

## Pilot error analysis

The eight retrieval prompts were written against known titles. Relevance judgements are sparse. They reward lexical overlap and favor BM25. All systems found every labelled document within five, but concept traversal lowered first-hit MRR from 1 to 0.917. Inspect generic concepts and citation hubs before increasing graph weight. Compare title-only and abstract conditions on an independent query set before selecting a default.

Entity measurements are multiset matches on normalized names per authored sentence, without span or type scoring. GAT and SAGE were missed and generic "network" overmatched. Pairwise resolution excludes unequal-length predictions and has only one aligned positive pair. A perfect result there is uninformative. Add independently annotated spans and ambiguous acronyms before making quality claims.

Timing uses a single warm process. Search clears the result cache each time. SQLite figures count batches of 200, graph operations enumerate two-hop destinations in memory. No network, model download or concurrent load included. See local.json for timings and peak process RSS. These tests establish no production targets.

Initial PyTorch 2.16 + PyG 2.8.1 failed on import because torch.jit.script was absent. An early benchmark crashed on duplicate extraction field names. Neither failure generated metrics.

## Citation check

Ten authored title-attribution examples include two positive paraphrases. Exact matching rejected both. Precision 1.0, recall 0.667, F1 0.8 and accuracy 0.8. No inference model was evaluated. No results were collected for human hypothesis scoring. See [the pilot study](../docs/paper.md) for the integrated report.

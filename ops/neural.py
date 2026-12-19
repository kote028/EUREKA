"""Measure local neural retrieval and verification on frozen pilot inputs."""

import json
import os
from pathlib import Path

from eureka.evaluate import retrieval
from eureka.graph import Knowledge
from eureka.ingest import sample
from eureka.search import Index
from eureka.verify import nli


def measure():
    os.environ.pop("RERANKER", None)
    papers = sample()
    graph = Knowledge(papers, ner="state/models/scibert-ner-scierc")
    index = Index(graph, True)
    first = retrieval(index)
    os.environ["RERANKER"] = "state/models/ms-marco-MiniLM-L-2-v2"
    index.search.cache_clear()
    rerank = retrieval(index)["hybrid"]
    examples = json.loads(Path("data/inference.json").read_text())
    clf = nli("state/models/nli-MiniLM2-L6-H768")
    predictions = clf(
        [dict(text=p, text_pair=h) for p, h, _ in examples],
        batch_size=8,
        truncation=True,
        max_length=512,
    )
    return dict(
        entities=len(graph.g),
        vectors=list(index.v.shape),
        channels=first,
        reranked_hybrid=rerank,
        nli=dict(
            n=len(examples),
            correct=sum(
                row[2] == pred["label"] for row, pred in zip(examples, predictions)
            ),
            predictions=predictions,
        ),
    )


if __name__ == "__main__":
    report = measure()
    Path("results/neural.json").write_text(json.dumps(report, indent=2))
    print(report)

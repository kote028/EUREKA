"""Build a read-only atlas from the frozen corpus. Never read API or user records."""

import json
from collections import Counter
from pathlib import Path

from eureka.discovery import design, gaps, propose
from eureka.graph import Knowledge
from eureka.ingest import Paper, sample
from eureka.search import Index


def snapshot():
    rows = sample() + [
        Paper(**item) for item in json.loads(Path("data/arxiv.json").read_text())
    ]
    rows.sort(key=lambda p: p.doi or p.source + ":" + p.id)
    if any(p.abstract or p.fulltext for p in rows):
        raise ValueError("Only bibliographic data allowed")
    k = Knowledge(rows, ner="state/models/scibert-ner-scierc")
    candidates = gaps(Index(k, True))
    terms = Counter(t for topics in k.topics.values() for t in topics)
    papers = [
        dict(
            id=p.id,
            title=p.title,
            year=p.year,
            url=p.url,
            topics=sorted(k.topics[p.id]),
            references=sorted(k.cites[p.id]),
        )
        for p in rows
    ]
    leads = [
        dict(
            question=propose(g)["question"],
            hypothesis=propose(g)["hypothesis"],
            method=g["method"],
            task=g["task"],
            signals=g["signals"],
            plan=design(g),
            sources=g["evidence"],
            joint=g["overlap"],
        )
        for g in candidates
    ]
    return dict(
        papers=papers,
        terms=dict(sorted(terms.items())),
        leads=leads,
        edges=k.g.number_of_edges(),
        nodes=len(k.g),
    )


if __name__ == "__main__":
    data = snapshot()
    Path("docs/atlas.json").write_text(
        json.dumps(data, separators=(",", ":"), allow_nan=False)
    )
    print(len(data["papers"]), data["nodes"], len(data["leads"]))

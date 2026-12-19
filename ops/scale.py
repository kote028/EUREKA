"""Build a separate expanded local database and measure uncached retrieval."""

import json
import os
import resource
import statistics
import time
from pathlib import Path

import numpy as np

from eureka.discovery import gaps
from eureka.graph import Knowledge
from eureka.ingest import Store, sample
from eureka.search import Index


def prepare():
    data = Path("data/arxiv.json")
    if not data.exists():
        rows = Store("sqlite:///state/scale.db").read()
        assert len(rows) == 1000 and all(
            not p.abstract and not p.fulltext for p in rows
        )
        data.write_text(
            json.dumps(
                [p.model_dump(exclude={"abstract", "fulltext"}) for p in rows], indent=1
            )
        )
    from eureka.ingest import Paper

    store = Store("sqlite:///state/expanded.db")
    store.save(sample() + [Paper(**p) for p in json.loads(data.read_text())])
    return store.read()


if __name__ == "__main__":
    rows = prepare()
    start = time.monotonic()
    k = Knowledge(rows, ner=os.environ["NER_MODEL"])
    index = Index(k, True)
    leads = gaps(index)
    built = time.monotonic() - start
    queries = list(json.load(open("data/queries.json")))
    times = []
    for q in queries:
        t = time.monotonic()
        hits = index.search(q, limit=25)
        assert hits
        times.append(time.monotonic() - t)
    result = dict(
        records=len(rows),
        nodes=len(k.g),
        edges=k.g.number_of_edges(),
        gaps=len(leads),
        build_seconds=built,
        uncached_queries=len(times),
        median_seconds=statistics.median(times),
        p95_seconds=float(np.percentile(times, 95)),
        peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    Path("results/expanded.json").write_text(json.dumps(result, indent=2))
    print(result)

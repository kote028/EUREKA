import json
import platform
import resource
import statistics
import time
from collections import Counter
from itertools import combinations
from pathlib import Path

import numpy as np

from .graph import Knowledge
from .ingest import Store, sample
from .nlp import extract
from .search import Index


def prf(tp, fp, fn):
    return dict(
        tp=tp,
        fp=fp,
        fn=fn,
        precision=tp / max(tp + fp, 1),
        recall=tp / max(tp + fn, 1),
        f1=2 * tp / max(2 * tp + fp + fn, 1),
    )


def entities():
    counts = Counter()
    labels = []
    for text, truth in json.load(open("data/entities.json")):
        pred = [m["name"] for m in extract(text)]
        a, b = Counter(truth), Counter(pred)
        counts.update(
            dict(
                tp=sum((a & b).values()),
                fp=sum((b - a).values()),
                fn=sum((a - b).values()),
            )
        )
        if len(truth) == len(pred):
            labels.extend(zip(truth, pred))
    pairs = [(a == b, x == y) for (a, x), (b, y) in combinations(labels, 2)]
    return dict(
        extraction=prf(**counts),
        aligned_resolution=prf(
            pairs.count((True, True)),
            pairs.count((False, True)),
            pairs.count((True, False)),
        ),
    )


def retrieval(index):
    queries = json.load(open("data/queries.json"))
    output = {}
    for mode in ["bm25", "vector", "fusion", "hybrid"]:
        rows = []
        for q, labels in queries.items():
            hits = index.search(q, mode, 5)
            ranks = [i for i, h in enumerate(hits, 1) if h["id"] in labels]

            def dcg(r):
                return sum(1 / np.log2(i + 1) for i in r)

            rows.append(
                [
                    len(ranks) / len(labels),
                    1 / min(ranks) if ranks else 0,
                    dcg(ranks) / dcg(range(1, min(len(labels), 5) + 1)),
                ]
            )
        output[mode] = dict(
            zip(["recall5", "mrr5", "ndcg5"], np.mean(rows, axis=0).tolist())
        )
    return output


def bench(fn, n):
    times = []
    for i in range(n):
        start = time.perf_counter()
        fn(i)
        times.append(1000 * (time.perf_counter() - start))
    return dict(
        n=n,
        p50_ms=float(np.median(times)),
        p95_ms=float(np.percentile(times, 95)),
        per_second=1000 / statistics.mean(times),
    )


if __name__ == "__main__":
    rows = sample()
    k = Knowledge(rows)
    idx = Index(k)
    qs = list(json.load(open("data/queries.json")))

    def query(i):
        idx.search.cache_clear()
        idx.search(qs[i % len(qs)])

    report = dict(
        **entities(),
        retrieval=retrieval(idx),
        papers=len(k.p),
        nodes=len(k.g),
        edges=k.g.number_of_edges(),
        citations=k.cites.number_of_edges(),
        system=platform.platform(),
        python=platform.python_version(),
        sql_insert_200=bench(lambda i: Store("sqlite://").save(rows), 10),
        search=bench(query, 160),
        two_hops=bench(
            lambda i: {z for x in k.cites[rows[i % len(rows)].id] for z in k.cites[x]},
            1000,
        ),
        extraction_latency=bench(
            lambda i: list(extract(rows[i % len(rows)].title)), 1000
        ),
        peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    Path("results/local.json").write_text(json.dumps(report, indent=2))

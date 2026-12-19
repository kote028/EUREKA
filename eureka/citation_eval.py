"""Exact excerpt attribution only. Deliberately includes paraphrase and hard negatives."""

import json
from pathlib import Path

from .evaluate import prf
from .graph import Knowledge
from .ingest import sample
from .verify import Claim, verify


def measure():
    k = Knowledge(sample())
    examples = json.load(open("data/citations.json"))
    pairs = []
    for pid, text, truth in examples:
        c = Claim(
            paper=pid,
            excerpt=text,
            method="",
            baseline="",
            dataset="",
            metric="",
            protocol="",
            direction="unknown",
        )
        pairs.append((truth, verify(k, c)["status"] == "excerpt located"))
    return dict(
        **prf(
            pairs.count((True, True)),
            pairs.count((False, True)),
            pairs.count((True, False)),
        ),
        accuracy=sum(a == b for a, b in pairs) / len(pairs),
    )


if __name__ == "__main__":
    Path("results/attribution.json").write_text(json.dumps(measure(), indent=2))

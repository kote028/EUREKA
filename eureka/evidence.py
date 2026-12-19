"""Bounded retrieval and evidence screening. No instructions are derived from source text."""

import os
from typing import Literal

from pydantic import BaseModel, Field

from .nlp import claims
from .verify import Claim, verify


class SearchTool(BaseModel):
    query: str = Field(min_length=1, max_length=250)
    mode: Literal["hybrid", "vector", "bm25"]
    limit: int = Field(ge=1, le=25, default=10)


def literature(idx, g):
    log = []
    hits = {}

    def request(spec):
        if len(log) >= 3:
            raise RuntimeError("Query budget exhausted")
        results = idx.search(spec.query, spec.mode, spec.limit)
        log.append(dict(**spec.model_dump(), hits=len(results)))
        for result in results:
            hits.setdefault(result["id"], result)

    request(SearchTool(query=g["method"] + " " + g["task"], mode="hybrid"))
    for topic in [g["method"], g["task"]]:
        if sum(topic in idx.k.topics[r] for r in hits) < 2:
            request(SearchTool(query=topic, mode="bm25"))
    return list(hits.values()), log


def evidence(k, s):
    g = s["gap"]
    hypothesis = s["proposal"]["hypothesis"]
    found = []
    for r in s["papers"]:
        p = k.p[r["id"]]
        for source in [p.abstract, p.fulltext]:
            for kind, sentence in claims(source):
                if kind != "Finding" or not (5 <= len(sentence) <= 1500):
                    continue
                if not any(x in sentence.casefold() for x in (g["method"], g["task"])):
                    continue
                c = Claim(
                    paper=p.id,
                    excerpt=sentence,
                    method="",
                    metric="",
                    baseline="",
                    dataset="",
                    protocol="",
                    direction="unknown",
                )
                result = verify(k, c, hypothesis, os.environ.get("NLI_MODEL"))
                if result["status"] == "excerpt located":
                    found.append(dict(paper=p.id, **result))
                if len(found) == 6:
                    return found
    return found

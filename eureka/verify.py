import re
from functools import lru_cache
from itertools import combinations
from typing import Literal

from pydantic import BaseModel, Field


class Claim(BaseModel):
    paper: str
    excerpt: str = Field(min_length=5, max_length=1500)
    method: str
    baseline: str
    metric: str
    dataset: str
    protocol: str
    direction: Literal["higher", "lower", "unknown"]


def compare(a, b):
    if a.paper == b.paper:
        return "same source"
    fields = ("method", "baseline", "metric", "dataset", "protocol")
    if any(not getattr(c, f).strip() for c in [a, b] for f in fields) or "unknown" in (
        a.direction,
        b.direction,
    ):
        return "insufficient context"
    if any(getattr(a, f).casefold() != getattr(b, f).casefold() for f in fields):
        return "different settings"
    return (
        "potential contradiction"
        if a.direction != b.direction
        else "consistent direction"
    )


@lru_cache(1)
def nli(model):
    from transformers import pipeline

    return pipeline("text-classification", model=model)


def verify(k, c, hypothesis=None, model=None):
    p = k.p.get(c.paper)
    if not p or c.excerpt not in (p.title + "\n" + p.abstract + "\n" + p.fulltext):
        return dict(status="unsupported citation")
    result = dict(
        status="excerpt located", url=p.url, excerpt=c.excerpt, entailment="unknown"
    )
    if model and hypothesis:
        result["entailment"] = nli(model)(
            {"text": c.excerpt, "text_pair": hypothesis}, truncation=True
        )
    return result


pattern = re.compile(
    r"(?P<method>[\w-]+) (?:achieves|has) (?P<direction>higher|lower) (?P<metric>[\w@.-]+) than (?P<baseline>[\w-]+) on (?P<dataset>[\w-]+) (?:with|under) (?P<protocol>[^.\n]+)",
    re.I,
)


def screen(k):
    claims = []
    for p in k.p.values():
        for m in pattern.finditer(p.abstract + " " + p.fulltext):
            fields = m.groupdict()
            fields["direction"] = fields["direction"].lower()
            if len(m[0]) <= 1500:
                claims.append(Claim(paper=p.id, excerpt=m[0], **fields))
    return [
        dict(a=a.model_dump(), b=b.model_dump(), status=compare(a, b))
        for a, b in combinations(claims, 2)
        if a.method == b.method and a.metric == b.metric and a.paper != b.paper
    ]

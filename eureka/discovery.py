from itertools import product

import networkx as nx
import numpy as np

METHODS = [
    "attention",
    "contrastive learning",
    "pre-training",
    "self-supervised",
    "fusion",
    "reinforcement learning",
    "spectral",
]
TASKS = {
    "forecasting": ("METR-LA", "MAE", "lower", "historical time windows"),
    "node classification": ("Cora", "accuracy", "higher", "fixed node masks"),
    "link prediction": ("ogbl-collab", "Hits@50", "higher", "official temporal split"),
    "recommendation": (
        "MovieLens 1M",
        "NDCG@10",
        "higher",
        "chronological user holdouts",
    ),
    "recognition": ("NTU RGB+D", "accuracy", "higher", "cross-subject split"),
}


def gaps(idx, predictions=None):
    k = idx.k
    groups = (
        nx.community.louvain_communities(k.cites.to_undirected(), seed=7)
        if k.cites.size()
        else []
    )
    cluster = {n: i for i, g in enumerate(groups) for n in g}
    end = max(p.year for p in k.p.values())
    out = []
    for a, b in product(METHODS, TASKS):
        left, right = ({p for p, t in k.topics.items() if term in t} for term in (a, b))
        if min(len(left), len(right)) < 2 or len(left & right) > 1:
            continue

        def center(s):
            v = idx.v[[idx.pos[n] for n in sorted(s)]].mean(0)
            return v / max(np.linalg.norm(v), 1e-9)

        sim = max(0.0, float(center(left) @ center(right)))
        links = sum(
            k.cites.has_edge(x, y) or k.cites.has_edge(y, x)
            for x, y in product(left, right)
        )
        boundary = sum(
            cluster.get(x) != cluster.get(y) for x, y in product(left, right)
        ) / (len(left) * len(right))
        recency = sum(k.p[x].year >= end - 2 for x in left | right) / len(left | right)
        coverage = len(left & right)
        prediction = (predictions or {}).get(tuple(sorted([a, b])))
        signals = dict(
            similarity=sim,
            bridges=links,
            boundary=boundary,
            recent_share=recency,
            co_mentions=coverage,
            historical_model=prediction,
        )
        strength = min(1, min(len(left), len(right)) / 6)
        score = (
            0.2 * sim
            + 0.15 * boundary
            + 0.15 * min(links / 3, 1)
            + 0.1 * recency
            + 0.15 * strength
            + 0.15 / (1 + coverage)
            + 0.1 * (prediction or 0)
        )

        def evidence(s):
            return sorted(s, key=lambda x: (-k.p[x].year, x))[:3]

        out.append(
            dict(
                method=a,
                task=b,
                signals=signals,
                score=score,
                confidence=strength * 0.6,
                evidence=[evidence(left - right), evidence(right - left)],
                overlap=evidence(left & right),
                warning="Coverage lead only. Titles can omit methods. Confidence is a support heuristic, not a novelty probability.",
            )
        )
    return sorted(out, key=lambda x: -x["score"])


def propose(g):
    a, b = g["method"], g["task"]
    dataset, metric, direction, split = TASKS[b]
    signal = g["signals"]
    return dict(
        status="Unvalidated proposal",
        question=f"Does adding {a} improve {b} on {dataset}?",
        hypothesis=f"With matched optimization budgets, the {a} variant will have {direction} mean {metric} than the baseline across paired seeds.",
        rationale=f"Separate title evidence for each topic with {signal['bridges']} cross-citations and {signal['co_mentions']} joint mentions warrants screening. No causal effect has been established.",
        background=g["evidence"],
        counter_search=g["overlap"],
        conflicts="Unknown until full-text review",
        limitations="Title selection bias, unverified dataset fit and possible confounding by parameter count.",
        feasibility="Check dataset rights, compute requirements and whether the baseline already contains the intervention.",
        scores=dict(
            relevance=signal["similarity"],
            evidence=g["confidence"],
            novelty_proxy=1 / (1 + signal["co_mentions"]),
            testability=sum(bool(x) for x in (metric, split, dataset, direction)) / 4,
        ),
    )


def design(g):
    dataset, metric, direction, split = TASKS[g["task"]]
    if (g["method"], g["task"]) == ("attention", "node classification"):
        return dict(
            dataset=dataset,
            metric=metric,
            direction=direction,
            split="Stratified 20 train per class, 500 validation and 1000 test. NumPy seed 2026.",
            baseline="GCN",
            intervention="GAT with one attention head",
            controls=[
                "two layers, 16 hidden channels",
                "dropout 0.5",
                "weight decay 0.0005",
                "minimum validation loss checkpoint",
                "row-normalized features and symmetrized edges",
            ],
            seeds=[7, 19, 43],
            epochs=100,
            optimizer="Adam",
            learning_rate=0.01,
            analysis="Mean paired test accuracy change. Positive favors GAT. Small parameter count differences remain.",
            execution="cora-v1",
        )
    return dict(
        dataset=dataset,
        metric=metric,
        direction=direction,
        split=split,
        baseline="GCN with task-specific head",
        intervention=g["method"],
        controls=[
            "identical data splits",
            "matched parameter budget",
            "same early stopping policy",
        ],
        seeds=[7, 19, 43],
        epochs=100,
        optimizer="Adam",
        learning_rate=0.001,
        analysis="Report paired differences per seed and mean. Reject directional hypothesis if mean fails to improve.",
        execution="Planning only. Requires independent dataset and protocol review.",
    )

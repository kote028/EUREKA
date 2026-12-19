"""Closed-world temporal prediction of first title co-mentions."""

import hashlib
import json
from itertools import combinations
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import average_precision_score, roc_auc_score
from torch import nn
from torch_geometric.nn import GATConv, RGCNConv, SAGEConv

from .graph import Knowledge
from .ingest import sample

STOP = {"graph", "graphs", "graph neural network", "learning", "network"}


def events(k):
    years = {}
    for p in sorted(k.p.values(), key=lambda x: x.year):
        for e in combinations(sorted(k.topics[p.id] - STOP), 2):
            years.setdefault(e, p.year)
    return years


def split(k, cut=2020):
    years = events(k)
    names = sorted({n for pair, t in years.items() if t <= cut for n in pair})
    pairs = list(combinations(range(len(names)), 2))
    y = np.array([years.get((names[a], names[b]), 9999) for a, b in pairs])
    return names, torch.tensor(pairs).T.contiguous(), y


class Predictor(nn.Module):
    def __init__(self, kind, n):
        super().__init__()
        self.x = nn.Parameter(torch.randn(n, 24) * 0.2)
        self.rel = nn.Parameter(torch.ones(24))
        self.layer = {
            "sage": lambda: SAGEConv(24, 24),
            "gat": lambda: GATConv(24, 24),
            "rgcn": lambda: RGCNConv(24, 24, 3),
            "distmult": lambda: None,
        }[kind]()

    def forward(self, pairs, edges, types):
        z = self.x
        if self.layer is not None:
            z = torch.tanh(
                self.layer(z, edges, types)
                if isinstance(self.layer, RGCNConv)
                else self.layer(z, edges)
            )
        a, b = pairs
        return (z[a] * self.rel * z[b]).sum(1)


def metrics(pairs, s, y, start, end):
    active = y > start
    target = (y <= end) & active
    ranks = []
    for i in np.where(target)[0]:
        for node in pairs[:, i]:
            mask = (pairs == node).any(0) & active & ~target
            ranks.append(1 + (s[mask] > s[i]).sum() + 0.5 * (s[mask] == s[i]).sum())
    r = np.array(ranks)
    return dict(
        n=int(target.sum()),
        MRR=float(np.mean(1 / r)),
        Hits1=float(np.mean(r <= 1)),
        Hits3=float(np.mean(r <= 3)),
        Hits10=float(np.mean(r <= 10)),
        AUROC=float(roc_auc_score(target[active], s[active])),
        AP=float(average_precision_score(target[active], s[active])),
    )


def run(k, seed, kind, cut=2020, epochs=80, output=None):
    torch.manual_seed(seed)
    torch.set_num_threads(1)
    names, pairs, y = split(k, cut)
    train = torch.tensor(y <= cut)
    e = pairs[:, train]
    edges = torch.cat([e, e.flip(0)], 1)

    def role(i):
        return k.g.nodes[names[i]]["kind"]

    types = torch.tensor(
        [
            0 if role(a) == role(b) else 1 if role(a) == "ResearchProblem" else 2
            for a, b in edges.T
        ]
    )
    if kind in ("common", "degree"):
        adj = torch.zeros(len(names), len(names))
        adj[edges[0], edges[1]] = 1
        mat = adj @ adj if kind == "common" else torch.outer(adj.sum(0), adj.sum(0))
        s = mat[pairs[0], pairs[1]].numpy()
    else:
        model = Predictor(kind, len(names))
        opt = torch.optim.Adam(model.parameters(), lr=0.015, weight_decay=1e-4)
        lossfn = nn.BCEWithLogitsLoss(pos_weight=(~train).sum() / train.sum())
        for _ in range(epochs):
            opt.zero_grad()
            logits = model(pairs, edges, types)
            loss = lossfn(logits, train.float())
            loss.backward()
            opt.step()
        model.eval()
        with torch.no_grad():
            s = model(pairs, edges, types).numpy()
        if output:
            torch.save(
                dict(
                    weights=model.state_dict(),
                    names=names,
                    edges=edges,
                    types=types,
                    cut=cut,
                    seed=seed,
                    kind=kind,
                    epochs=epochs,
                ),
                output / f"{kind}-{seed}.pt",
            )
    return dict(
        model=kind,
        seed=seed,
        nodes=len(names),
        train=int(train.sum()),
        validation=metrics(pairs.numpy(), s, y, cut, cut + 1),
        test=metrics(pairs.numpy(), s, y, cut + 1, 2024),
    )


if __name__ == "__main__":
    out = Path("results")
    k = Knowledge(sample())
    results = [
        run(k, seed, model, output=out)
        for model in ["common", "degree", "distmult", "sage", "gat", "rgcn"]
        for seed in ([7] if model in ["common", "degree"] else [7, 19, 43])
    ]
    (out / "links.json").write_text(
        json.dumps(
            dict(
                sha256=hashlib.sha256(
                    Path("data/papers.json").read_bytes()
                ).hexdigest(),
                runs=results,
            ),
            indent=2,
        )
    )
    for row in results:
        print(row["model"], row["seed"], row["test"])


def forecast(path):
    """Score every candidate using a saved historical predictor."""
    state = torch.load(path, map_location="cpu", weights_only=True)
    names = state["names"]
    model = Predictor(state["kind"], len(names))
    model.load_state_dict(state["weights"])
    model.eval()
    pairs = torch.tensor(list(combinations(range(len(names)), 2))).T
    with torch.no_grad():
        scores = model(pairs, state["edges"], state["types"]).sigmoid()
    return {(names[a], names[b]): float(v) for (a, b), v in zip(pairs.T, scores)}

"""One fixed transductive benchmark. Only accepts mounted, digest-checked data."""

import json
from pathlib import Path

import numpy as np
import torch
from torch_geometric.nn import GATConv, GCNConv


def load():
    data = np.loadtxt("/corpus/cora.content", dtype=str)
    assert data.shape == (2708, 1435)
    vertices = {node: i for i, node in enumerate(data[:, 0])}
    x = torch.from_numpy(data[:, 1:-1].astype("float32"))
    x = x / x.sum(1, keepdim=True).clamp(min=1)
    y = torch.from_numpy(np.unique(data[:, -1], return_inverse=True)[1].reshape(-1))
    edges = set()
    for line in Path("/corpus/cora.cites").read_text().splitlines():
        a, b = (vertices[v] for v in line.split())
        edges.update([(a, b), (b, a)])
    edge = torch.tensor(sorted(edges)).T.contiguous()
    rng = np.random.default_rng(2026)
    train = np.concatenate(
        [
            rng.choice(np.flatnonzero(y.numpy() == i), 20, replace=False)
            for i in range(7)
        ]
    )
    rest = rng.permutation(np.setdiff1d(np.arange(len(y)), train))
    return x, y, edge, train, rest[:500], rest[500:1500]


class Net(torch.nn.Module):
    def __init__(self, layer):
        super().__init__()
        self.a = layer(1433, 16)
        self.b = layer(16, 7)

    def forward(self, x, e):
        z = self.a(x, e).relu()
        return self.b(torch.nn.functional.dropout(z, 0.5, self.training), e)


def fit(data, layer, seed):
    x, y, e, train, valid, test = data
    torch.manual_seed(seed)
    model = Net(layer)
    opt = torch.optim.Adam(model.parameters(), lr=0.01, weight_decay=5e-4)
    best = float("inf")
    for _ in range(100):
        opt.zero_grad()
        loss = torch.nn.functional.cross_entropy(model.train()(x, e)[train], y[train])
        loss.backward()
        opt.step()
        with torch.inference_mode():
            scores = model.eval()(x, e)
            val = torch.nn.functional.cross_entropy(scores[valid], y[valid]).item()
            if val < best:
                best = val
                selected = scores.clone()
    return (selected[test].argmax(1) == y[test]).float().mean().item()


if __name__ == "__main__":
    torch.set_num_threads(1)
    data = load()
    print(
        json.dumps(
            {
                name: {seed: fit(data, layer, seed) for seed in (7, 19, 43)}
                for name, layer in [("baseline", GCNConv), ("variant", GATConv)]
            }
        )
    )

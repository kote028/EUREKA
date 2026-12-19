import pytest

pytest.importorskip("torch_geometric")
from eureka.graph import Knowledge
from eureka.ingest import sample
from eureka.train import run, split


def test_no_future_features():
    full = Knowledge(sample())
    prior = Knowledge([p for p in sample() if p.year <= 2020])
    names, pairs, y = split(full)
    a, b, t = split(prior)
    assert names == a and (pairs == b).all() and ((y <= 2020) == (t <= 2020)).all()
    for m in ["distmult", "sage", "gat", "rgcn"]:
        assert 0 < run(full, 7, m, epochs=2)["test"]["MRR"] <= 1


def test_checkpoint(tmp_path):
    from eureka.train import forecast

    k = Knowledge(sample())
    run(k, 19, "sage", epochs=2, output=tmp_path)
    values = forecast(tmp_path / "sage-19.pt")
    assert len(values) > 100 and all(0 <= x <= 1 for x in values.values())

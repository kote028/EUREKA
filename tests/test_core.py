from eureka.ingest import Store, sample


def test_replay():
    s = Store("sqlite://")
    s.save(sample())
    n = len(s.read())
    s.save(sample())
    assert n == len(s.read()) > 100


from eureka.nlp import extract


def test_entities():
    assert [
        m["name"] for m in extract("Graph neural networks (GNN) on Cora. GNN accuracy")
    ] == ["graph neural network"] * 2 + ["cora", "graph neural network", "accuracy"]
    assert not list(extract("General Number Notation (GNN)"))


from pyshacl import validate
from rdflib import RDF, Graph, Namespace


def test_shape():
    e = Namespace("https://eureka.local/v1/")
    g = Graph().parse("ontology/core.ttl")
    g.add((e.bad, RDF.type, e.ResearchPaper))
    assert not validate(g, shacl_graph="ontology/shapes.ttl")[0]


from eureka.graph import Knowledge


def test_graph(tmp_path):
    k = Knowledge(sample())
    a, b = next(iter(k.cites.edges))
    assert k.g[a][b]["CITES"]["source"] == k.p[a].url
    assert k.snapshot(tmp_path).exists()


import pytest

from eureka.graph import E
from eureka.reason import reason


def test_inference():
    g = Graph().parse("ontology/core.ttl")
    g.add((E.x, RDF.type, E.Algorithm))
    assert (E.x, RDF.type, E.ScientificConcept) in reason(g)
    g.add((E.x, RDF.type, E.ResearchPaper))
    with pytest.raises(ValueError, match="Disjoint"):
        reason(g)


from eureka.search import Index


def test_retrieval():
    idx = Index(Knowledge(sample()))
    for mode in ["bm25", "vector", "hybrid", "fusion"]:
        hits = idx.search("traffic forecasting", mode)
        assert hits and all(idx.k.p[x["id"]].title == x["excerpt"] for x in hits)
    assert idx.search("zzxxqq") == []


from eureka.discovery import gaps


def test_gaps():
    leads = gaps(Index(Knowledge(sample())))
    assert leads and all(
        all(g["evidence"]) and g["warning"] and g["signals"]["co_mentions"] <= 1
        for g in leads
    )


from eureka.discovery import design, propose


def test_proposal():
    for g in gaps(Index(Knowledge(sample()))):
        p = propose(g)
        assert (
            p["status"] == "Unvalidated proposal"
            and design(g)["metric"] in p["hypothesis"]
        )
        assert all(0 <= v <= 1 for v in p["scores"].values())


from eureka.agents import execute, workflow


def test_agents(tmp_path):
    idx = Index(Knowledge(sample()))
    path = tmp_path / "memory.db"
    flow = workflow(idx, path)
    s = execute(flow, "run", gaps(idx)[0])
    assert s["pending"] and "report" not in s
    done = execute(workflow(idx, path), "run", approve=True)
    assert len(done["history"]) == 8 and done["verified"] and done["report"]
    execute(flow, "other", gaps(idx)[0])
    assert not execute(flow, "other", approve=False)["report"]


from eureka.verify import Claim, compare, screen, verify


def test_conflict():
    rows = sample()[:2]
    rows[0].abstract = "X has higher F1 than Y on Cora with fixed masks."
    rows[1].abstract = rows[0].abstract.replace("higher", "lower")
    k = Knowledge(rows)
    case = screen(k)[0]
    assert case["status"] == "potential contradiction"
    a, b = Claim(**case["a"]), Claim(**case["b"])
    assert (
        compare(a, b.model_copy(update={"protocol": "random"})) == "different settings"
    )
    assert verify(k, a)["entailment"] == "unknown"
    assert (
        verify(k, a.model_copy(update={"paper": b.paper}))["status"]
        == "unsupported citation"
    )


from eureka.experiments import Trial, record


def test_trial(tmp_path):
    idx = Index(Knowledge(sample()))
    flow = workflow(idx, tmp_path / "run.db")
    pending = execute(flow, "trial", gaps(idx)[0])
    values = {i: 1 for i in [7, 19, 43]}
    t = Trial(baseline=values, variant=values)
    with pytest.raises(ValueError):
        record(pending, t, tmp_path)
    run = execute(flow, "trial", approve=True)
    assert not record(run, t, tmp_path)["improved"]
    assert "seeds" in run["report"] and "baseline" in run["report"]


def test_rights(tmp_path):
    from eureka.fulltext import attach

    s = Store("sqlite://")
    rows = sample()[:1]
    s.save(rows)
    path = tmp_path / "paper.txt"
    path.write_text("We propose GraphSAGE. We evaluated on Cora.")
    with pytest.raises(ValueError):
        attach(s, rows[0].id, path, "")
    attach(s, rows[0].id, path, "https://example.org/license")
    s.save(rows)
    assert Knowledge(s.read()).g.has_edge(rows[0].id, "cora", "EVALUATED_ON")


def test_citation_eval():
    from eureka.citation_eval import measure

    assert measure()["fn"] == 2


def test_sparql(tmp_path):
    from eureka.project import project

    rows = sample()
    source = next(p for p in rows if set(p.refs) & {q.id for q in rows})
    dest = next(p for p in rows if p.id in source.refs)
    assert project(Knowledge([source, dest]), tmp_path)


def test_vector_store():
    idx = Index(Knowledge(sample()))
    idx.publish(":memory:")
    assert idx.search("traffic forecasting", "vector")[0]["url"].startswith("https://")


def test_screened_evidence_and_search_budget(tmp_path):
    from eureka.evidence import evidence, literature

    rows = sample()
    rows[0].abstract = "Attention improves accuracy under fixed conditions."
    k = Knowledge(rows)
    g = dict(method="attention", task="node classification")
    hits, log = literature(Index(k), g)
    assert hits and 1 <= len(log) <= 3
    result = evidence(
        k, dict(gap=g, proposal={"hypothesis": "test"}, papers=[{"id": rows[0].id}])
    )
    assert (
        result[0]["excerpt"] == rows[0].abstract
        and result[0]["entailment"] == "unknown"
    )


def test_feature_cache(tmp_path, monkeypatch):
    import numpy as np

    from eureka.cache import cached

    monkeypatch.setenv("FEATURE_CACHE", str(tmp_path))
    value = cached("vectors", ["a"], lambda: np.eye(2))
    assert np.array_equal(value, cached("vectors", ["a"], lambda: None))
    assert cached("mentions", ["b"], lambda: ["b"]) == ["b"]
    assert cached("mentions", ["c"], lambda: ["c"]) == ["c"]


def test_neural_bio():
    from eureka.science import spans

    assert list(
        spans([("B-Method", 0.9), ("I-Method", 0.8), ("B-Task", 0.7), ("O", 0.9)])
    ) == [(0, 1, "Method", 0.8), (2, 2, "Task", 0.7)]


def test_sandbox_rejects_non_allowlisted_plan():
    from eureka.sandbox import execute_trial

    with pytest.raises(ValueError, match="fixed Cora"):
        execute_trial({"decision": "approved", "plan": {"dataset": "Other"}}, True)

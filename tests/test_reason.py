import pytest
from rdflib import OWL, RDF, Graph

from eureka.graph import E
from eureka.reason import reason


@pytest.mark.parametrize(
    "facts,issue",
    [
        ([(E.a, OWL.sameAs, E.b), (E.a, OWL.differentFrom, E.b)], "identities"),
        ([(E.a, RDF.type, OWL.Nothing)], "Nothing"),
        ([(E.r, RDF.type, OWL.IrreflexiveProperty), (E.a, E.r, E.a)], "Irreflexive"),
        (
            [(E.r, RDF.type, OWL.AsymmetricProperty), (E.a, E.r, E.b), (E.b, E.r, E.a)],
            "Asymmetric",
        ),
    ],
)
def test_conflicts(facts, issue):
    graph = Graph()
    for triple in facts:
        graph.add(triple)
    with pytest.raises(ValueError, match=issue):
        reason(graph)

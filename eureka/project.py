"""Materialize one immutable graph and run a local SPARQL analysis."""

import os
from pathlib import Path

from pyshacl import validate

from .graph import Knowledge
from .ingest import Store, sample


def project(k, folder):
    dest = k.snapshot(folder)
    g = k.rdf()
    extensions = Path(folder) / "extensions.ttl"
    if extensions.exists():
        g.parse(extensions)
    conforms, _, message = validate(g, shacl_graph="ontology/shapes.ttl")
    if not conforms:
        raise ValueError(message)
    g.serialize(dest.with_suffix(".ttl"), format="turtle")
    query = """PREFIX e: <https://eureka.local/v1/>
 SELECT ?paper (COUNT(?citing) AS ?count) WHERE {
 ?citing e:CITES ?paper .
 } GROUP BY ?paper ORDER BY DESC(?count) LIMIT 10"""
    return list(g.query(query))


if __name__ == "__main__":
    k = Knowledge(Store().read() or sample(),ner=os.getenv("NER_MODEL"))
    for paper, count in project(k, os.getenv("EUREKA_STATE", "state")):
        print(paper, count)

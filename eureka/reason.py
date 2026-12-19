from owlrl import DeductiveClosure, OWLRL_Semantics
from pyshacl import validate
from rdflib import OWL, RDF, Graph


def reason(g):
    out = Graph()
    out += g
    DeductiveClosure(OWLRL_Semantics).expand(out)
    for a, b in out.subject_objects(OWL.disjointWith):
        if set(out.subjects(RDF.type, a)) & set(out.subjects(RDF.type, b)):
            raise ValueError("Disjoint classes overlap")
    if any(out.subjects(RDF.type, OWL.Nothing)):
        raise ValueError("Instance of owl:Nothing")
    for a, b in out.subject_objects(OWL.differentFrom):
        if a == b or (a, OWL.sameAs, b) in out:
            raise ValueError("Conflicting individual identities")
    for relation in out.subjects(RDF.type, OWL.IrreflexiveProperty):
        if any(a == b for a, b in out.subject_objects(relation)):
            raise ValueError("Irreflexive property used on the same individual")
    for relation in out.subjects(RDF.type, OWL.AsymmetricProperty):
        if any((b, relation, a) in out for a, b in out.subject_objects(relation)):
            raise ValueError("Asymmetric property used in both directions")
    ok, _, msg = validate(out, shacl_graph="ontology/shapes.ttl")
    if not ok:
        raise ValueError(msg)
    return out - g

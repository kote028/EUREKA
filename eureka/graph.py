import hashlib
import json
import os
from pathlib import Path
from urllib.parse import quote

import networkx as nx
from rdflib import RDF, Graph, Literal, Namespace, URIRef

from .nlp import claims, extract

E = Namespace("https://eureka.local/v1/")


def uri(s):
    return E[quote(s, safe="")]


class Knowledge:
    def __init__(self, rows, ner=None):
        rows = list(rows)
        annotations = [[] for _ in rows]
        if ner:
            from .cache import cached
            from .science import annotate

            texts = [p.title + ". " + p.abstract for p in rows]
            annotations = cached(
                "scibert-v1", [str(ner), texts], lambda: annotate(texts, ner)
            )
        self.p = {p.id: p for p in rows}
        self.g = g = nx.MultiDiGraph()
        mapping = {p.doi: p.id for p in rows if p.doi}
        for p in rows:
            g.add_node(p.id, kind="ResearchPaper", label=p.title, year=p.year)
        for p, additional in zip(rows, annotations, strict=True):

            def edge(dst, rel, excerpt, c=1.0):
                g.add_edge(
                    p.id,
                    dst,
                    key=rel,
                    relation=rel,
                    evidence=excerpt,
                    source=p.url,
                    time=p.fetched,
                    confidence=c,
                    status="observed",
                )

            for r in sorted(set(p.refs)):
                dest = mapping.get(r, r)
                if dest in self.p and dest != p.id:
                    edge(dest, "CITES", r)
            for name in p.authors:
                node = "author:" + name
                g.add_node(node, kind="Author", label=name)
                edge(node, "AUTHORED_BY", name)
            content = p.title + ". " + p.abstract + ". " + p.fulltext
            rules = list(extract(content))
            known = {m["name"] for m in rules}
            for m in rules + [x for x in additional if x["name"] not in known]:
                name = m["name"]
                if name in self.p or name.startswith("author:"):
                    continue
                if name not in g or "tag" not in m:
                    g.add_node(name, kind=m["kind"], label=name)
                edge(name, "MENTIONS", m["quote"], m.get("confidence", 0.8))
                g[p.id][name]["MENTIONS"].update(
                    start=m["start"],
                    end=m["end"],
                    extractor="SciBERT" if "tag" in m else "dictionary",
                )
                prior = content[: m["start"]].lower().strip()
                for cue, rel in [
                    ("propose", "PROPOSES"),
                    ("improves upon", "IMPROVES_UPON"),
                    ("depends on", "DEPENDS_ON"),
                    ("evaluated on", "EVALUATED_ON"),
                    ("addresses", "ADDRESSES"),
                ]:
                    if prior.endswith(cue) and (
                        rel != "EVALUATED_ON" or m["kind"] == "Dataset"
                    ):
                        edge(
                            name, rel, content[max(0, m["start"] - 60) : m["end"]], 0.55
                        )
            for i, (kind, line) in enumerate(claims(p.abstract + " " + p.fulltext)):
                key = f"{p.id}#{i}"
                g.add_node(key, kind=kind, label=line)
                edge(
                    key,
                    "HAS_LIMITATION" if kind == "Limitation" else "MENTIONS",
                    line,
                    0.5,
                )
        self.topics = {
            p: {n for n in g[p] if "MENTIONS" in g[p][n] and not n.startswith(p + "#")}
            for p in self.p
        }
        self.cites = nx.DiGraph()
        self.cites.add_nodes_from(self.p)
        self.cites.add_edges_from(
            (a, b) for a, b, k in g.edges(keys=True) if k == "CITES"
        )

    def snapshot(self, path="state"):
        folder = Path(path)
        folder.mkdir(exist_ok=True)
        raw = json.dumps(nx.node_link_data(self.g), sort_keys=True)
        dest = folder / (hashlib.sha256(raw.encode()).hexdigest() + ".json")
        if not dest.exists():
            dest.write_text(raw)
        return dest

    def rdf(self):
        g = Graph().parse("ontology/core.ttl")
        for n, d in self.g.nodes(data=True):
            g.add((uri(n), RDF.type, E[d["kind"]]))
            g.add((uri(n), E.title, Literal(d["label"])))
            if "year" in d:
                g.add((uri(n), E.year, Literal(d["year"])))
        for a, b, d in self.g.edges(data=True):
            predicate = E[d["relation"]]
            g.add((uri(a), predicate, uri(b)))
            ref = E[
                "assertion/"
                + hashlib.sha256(str((a, b, d["relation"])).encode()).hexdigest()
            ]
            for k, v in [
                (RDF.type, E.Assertion),
                (RDF.subject, uri(a)),
                (RDF.predicate, predicate),
                (RDF.object, uri(b)),
            ]:
                g.add((ref, k, v))
            for k, v in d.items():
                g.add((ref, E[k], URIRef(v) if k == "source" else Literal(v)))
        return g

    def publish(self, url):
        from neo4j import GraphDatabase

        version = self.snapshot().stem
        with GraphDatabase.driver(
            url, auth=("neo4j", os.environ["GRAPH_PASSWORD"])
        ) as driver:
            driver.execute_query(
                "CREATE CONSTRAINT identity IF NOT EXISTS FOR (n:Entity) REQUIRE (n.version,n.id) IS UNIQUE"
            )
            driver.execute_query(
                "UNWIND $rows AS row MERGE (n:Entity {version:$v,id:row.id}) SET n += row.props",
                rows=[dict(id=n, props=d) for n, d in self.g.nodes(data=True)],
                v=version,
            )
            for rel in {d["relation"] for _, _, d in self.g.edges(data=True)}:
                driver.execute_query(
                    "UNWIND $rows AS row MATCH (a:Entity {version:$v,id:row.a}),(b:Entity {version:$v,id:row.b}) MERGE (a)-[r:"
                    + rel
                    + "]->(b) SET r += row.props",
                    rows=[
                        dict(a=a, b=b, props=d)
                        for a, b, d in self.g.edges(data=True)
                        if d["relation"] == rel
                    ],
                    v=version,
                )
        return version

import os
import re
from functools import lru_cache

import numpy as np
from rank_bm25 import BM25Okapi
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from .cache import cached
from .ingest import Paper
from .nlp import embed, extract


def tokens(q):
    return re.findall(r"\w+", q.lower())


class Index:
    def __init__(self, k, neural=False):
        self.k = k
        self.ids = list(k.p)
        texts = [p.title + " " + p.abstract + " " + p.fulltext for p in k.p.values()]
        self.bm = BM25Okapi(list(map(tokens, texts)))
        self.tf = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        x = self.tf.fit_transform(texts)
        self.neural = neural
        self.svd = TruncatedSVD(
            n_components=max(1, min(64, len(texts) - 1)), random_state=42
        )
        self.v = normalize(
            cached(
                "vectors",
                [(p.title, p.abstract) for p in k.p.values()],
                lambda: embed(list(k.p.values())),
            )
            if neural
            else self.svd.fit_transform(x)
        )
        self.pos = {n: i for i, n in enumerate(self.ids)}
        self.remote = None
        self.driver = None

    def use_graph(self, url, version):
        from neo4j import GraphDatabase

        self.driver = GraphDatabase.driver(
            url, auth=("neo4j", os.environ["GRAPH_PASSWORD"])
        )
        self.version = version
        self.search.cache_clear()

    def traverse(self, terms):
        if not terms:
            return
        if self.driver is None:
            for term in terms:
                for pid in self.k.g.pred.get(term, {}):
                    if "MENTIONS" in self.k.g[pid][term]:
                        yield pid, self.k.cites[pid]
            return
        rows, _, _ = self.driver.execute_query(
            """
          UNWIND range(0,size($terms)-1) AS i
          MATCH (paper:Entity {version:$version})-[:MENTIONS]->(concept:Entity {version:$version})
          WHERE concept.id=$terms[i]
          OPTIONAL MATCH (paper)-[:CITES]->(ref)
          RETURN i,paper.id AS pid,collect(ref.id) AS cited
        """,
            terms=terms,
            version=self.version,
        )
        for row in rows:
            yield row["pid"], row["cited"]

    def publish(self, url):
        from qdrant_client import QdrantClient, models

        client = (
            QdrantClient(":memory:") if url == ":memory:" else QdrantClient(url=url)
        )
        name = (
            "papers_"
            + self.k.snapshot().stem[:12]
            + ("_specter" if self.neural else "_lsa")
        )
        if not client.collection_exists(name):
            client.create_collection(
                name,
                vectors_config=models.VectorParams(
                    size=self.v.shape[1], distance=models.Distance.COSINE
                ),
            )
        client.upload_collection(
            name,
            vectors=self.v,
            ids=list(range(len(self.ids))),
            payload=[{"paper": x} for x in self.ids],
            wait=True,
        )
        self.remote = client, name
        self.search.cache_clear()

    @lru_cache(256)
    def search(self, q, mode="hybrid", limit=10):
        vec = normalize(
            embed(
                [
                    Paper(
                        id="query",
                        title=q,
                        url="https://eureka.local/query",
                        year=0,
                        source="query",
                    )
                ]
            )
            if self.neural
            else self.svd.transform(self.tf.transform([q]))
        )[0]
        dense = self.v @ vec
        lexical = self.bm.get_scores(tokens(q))

        def order(x):
            return [int(i) for i in np.argsort(-x, kind="stable") if x[i] > 1e-8]

        ranks = {"bm25": order(lexical), "vector": order(dense)}
        if self.remote:
            client, name = self.remote
            ranks["vector"] = [
                int(r.id)
                for r in client.query_points(name, query=vec.tolist(), limit=50).points
                if r.score > 0
            ]
        graph = np.zeros(len(self.ids))
        if mode == "hybrid":
            terms = [m["name"] for m in extract(q)]
            for p, refs in self.traverse(terms):
                graph[self.pos[p]] += 1
                for n in refs:
                    graph[self.pos[n]] += 0.15
        ranks["graph"] = order(graph)
        scores = np.zeros(len(graph))
        for channel in (
            ranks
            if mode == "hybrid"
            else ["bm25", "vector"]
            if mode == "fusion"
            else [mode]
        ):
            for rank, i in enumerate(ranks[channel][:50]):
                scores[i] += 1 / (61 + rank)
        hits = order(scores)
        if hits and mode == "hybrid" and os.getenv("RERANKER"):
            batch = hits[:30]
            logits = reranker().predict(
                [(q, self.k.p[self.ids[i]].title) for i in batch]
            )
            hits = [batch[j] for j in np.argsort(-logits)] + hits[30:]
        return [
            dict(
                id=self.ids[i],
                score=float(scores[i]),
                excerpt=self.k.p[self.ids[i]].title,
                url=self.k.p[self.ids[i]].url,
            )
            for i in hits[:limit]
        ]


@lru_cache(1)
def reranker():
    from sentence_transformers import CrossEncoder

    return CrossEncoder(os.environ["RERANKER"])

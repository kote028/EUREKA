import json
import os
from pathlib import Path

from neo4j import GraphDatabase

from eureka.graph import Knowledge
from eureka.ingest import sample
from eureka.search import Index


def check():
    k = Knowledge(sample())
    idx = Index(k)
    q = "traffic forecasting"
    local = idx.search(q)
    url = os.getenv("NEO4J_URL", "bolt://127.0.0.1:17687")
    version = k.publish(url)
    k.publish(url)
    with GraphDatabase.driver(
        url, auth=("neo4j", os.environ["GRAPH_PASSWORD"])
    ) as driver:
        rows, _, _ = driver.execute_query(
            "MATCH (n:Entity {version:$v}) RETURN count(n) AS n", v=version
        )
        assert rows[0]["n"] == len(k.g)
        rows, _, _ = driver.execute_query(
            "MATCH (n:Entity {version:$v})-[r]->() RETURN count(r) AS n", v=version
        )
        assert rows[0]["n"] == k.g.number_of_edges()
    idx.use_graph(url, version)
    assert idx.search(q) == local
    idx.publish(os.getenv("QDRANT_URL", "http://127.0.0.1:16333"))
    idx.search.cache_clear()
    remote = idx.search(q)
    assert [x["id"] for x in remote] == [x["id"] for x in local]
    Path("results/projections.json").write_text(
        json.dumps(
            dict(
                snapshot=version,
                nodes=len(k.g),
                relationships=k.g.number_of_edges(),
                query=q,
                matching_top10=[x["id"] for x in remote],
            ),
            indent=2,
        )
    )
    idx.driver.close()


if __name__ == "__main__":
    check()

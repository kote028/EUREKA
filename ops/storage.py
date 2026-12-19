import json
import os
from pathlib import Path

from redis import Redis
from sqlalchemy import text

from eureka.graph import Knowledge
from eureka.ingest import Store, sample
from eureka.search import Index

s = Store()
s.save(sample())
s.save(sample())
rows = s.read()
assert len(rows) == 200
idx = Index(Knowledge(rows))
client = Redis.from_url(os.environ["REDIS_URL"])
q = "attention"
payload = idx.search(q)
client.setex(q, 60, json.dumps(payload))
assert json.loads(client.get(q)) == payload
with s.db.connect() as conn:
    report = dict(
        postgres=conn.scalar(text("SHOW server_version")),
        redis=client.info()["redis_version"],
        rows_after_replay=len(rows),
        cached_hits=len(payload),
    )
Path("results/storage.json").write_text(json.dumps(report, indent=2))
print(report)

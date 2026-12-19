import asyncio
import json
import os
import time
from pathlib import Path

import httpx
import numpy as np


async def main():
    queries = list(json.loads(Path("data/queries.json").read_text()))
    async with httpx.AsyncClient(
        base_url="http://127.0.0.1:8000",
        headers={"Authorization": "Bearer " + os.environ["READER_KEY"]},
    ) as c:
        lat = []

        async def worker(i):
            for j in range(40):
                start = time.perf_counter()
                r = await c.get(
                    "/search", params={"q": queries[(i + j) % len(queries)]}
                )
                r.raise_for_status()
                assert r.json()["hits"]
                lat.append((time.perf_counter() - start) * 1000)

        start = time.perf_counter()
        await asyncio.gather(*(worker(i) for i in range(4)))
        duration = time.perf_counter() - start
        report = dict(
            concurrency=4,
            requests=len(lat),
            workload="repeated 8 queries, local HTTP with cache",
            seconds=duration,
            rps=len(lat) / duration,
            p50_ms=np.median(lat),
            p95_ms=np.percentile(lat, 95),
        )
        Path("results/http.json").write_text(json.dumps(report, indent=2))


asyncio.run(main())

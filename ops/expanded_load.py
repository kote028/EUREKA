"""Loopback neural API benchmark with a fixed, disjoint set of title fragments."""

import asyncio
import json
import os
import time
from pathlib import Path

import httpx
import numpy as np


async def main():
    async with httpx.AsyncClient(
        base_url="http://127.0.0.1:8000",
        timeout=45,
        headers={"Authorization": "Bearer " + os.environ["READER_KEY"]},
    ) as c:
        workspace = (await c.get("/workspace")).raise_for_status().json()
        assert workspace["encoder"] == "SPECTER2" and len(workspace["papers"]) == 1200
        queries = list(
            dict.fromkeys(
                " ".join(p["title"].split()[:7])[:245]
                for p in workspace["papers"]
                if len(p["title"]) > 40
            )
        )[:80]

        async def timed(q):
            t = time.perf_counter()
            response = await c.get("/search", params={"q": q})
            response.raise_for_status()
            assert response.json()["hits"]
            return (time.perf_counter() - t) * 1000

        result = {
            "snapshot": workspace["version"],
            "concurrency": 4,
            "workload": "80 unique seven-word title prefixes then identical replay, warmed models, local HTTP",
        }
        for mode in ["first_pass", "repeat"]:
            times = []
            start = time.perf_counter()
            for i in range(0, len(queries), 4):
                times.extend(
                    await asyncio.gather(*(timed(q) for q in queries[i : i + 4]))
                )
            result[mode] = dict(
                requests=len(times),
                rps=len(times) / (time.perf_counter() - start),
                p50_ms=float(np.median(times)),
                p95_ms=float(np.percentile(times, 95)),
            )
        Path("results/neural-http.json").write_text(json.dumps(result, indent=2))
        print(result)


if __name__ == "__main__":
    asyncio.run(main())

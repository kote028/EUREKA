"""Eight persistent clients exercising title search and actual citation links."""

import asyncio
import json
import os
import time
import httpx
import numpy as np


async def main():
    times = []
    terms = [
        "graph",
        "deep learning",
        "network",
        "classification",
        "image",
        "attention",
        "learning",
        "language",
    ]
    async with httpx.AsyncClient(
        base_url="http://127.0.0.1:3000/api/",
        headers={"Authorization": "Bearer " + os.environ["READER_KEY"]},
        trust_env=False,
    ) as c:

        async def fetch(**params):
            start = time.perf_counter()
            result = await c.get("archive", params=params)
            result.raise_for_status()
            items = result.json()["items"]
            if not items:
                raise RuntimeError("Unexpected empty result")
            times.append(1000 * (time.perf_counter() - start))
            return items

        async def worker(i):
            for j in range(15):
                items = await fetch(q=terms[(i + j) % 8], offset=20 * (j % 3))
                field, direction = (
                    ("incoming", "citations") if j % 2 else ("outgoing", "references")
                )
                paper = next(p for p in items if p[field])
                await fetch(paper=paper["id"], direction=direction)

        start = time.perf_counter()
        await asyncio.gather(*(worker(i) for i in range(8)))
        duration = time.perf_counter() - start
        print(
            json.dumps(
                dict(
                    requests=len(times),
                    errors=0,
                    clients=8,
                    terms=terms,
                    seconds=duration,
                    rps=len(times) / duration,
                    p50_ms=float(np.median(times)),
                    p95_ms=float(np.percentile(times, 95)),
                ),
                indent=2,
            )
        )


if __name__ == "__main__":
    asyncio.run(main())

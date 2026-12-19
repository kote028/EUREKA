import asyncio
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import httpx
from defusedxml import ElementTree as ET
from pydantic import BaseModel, Field
from sqlalchemy import JSON, Column, MetaData, String, Table, create_engine, select
from sqlalchemy.orm import Session


class Paper(BaseModel):
    id: str
    title: str = Field(min_length=1, max_length=1500)
    year: int
    url: str = Field(pattern=r"^https?://")
    source: str
    doi: str = ""
    authors: list[str] = []
    refs: list[str] = []
    citations: int = 0
    abstract: str = ""
    fulltext: str = ""
    text_sha256: str = ""
    license: str = "metadata only"
    fetched: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


def doi(s):
    return (s or "").lower().removeprefix("https://doi.org/")


def alex(x):
    words = x.get("abstract_inverted_index") or {}
    return Paper(
        id=x["id"].split("/")[-1],
        title=x["title"],
        year=x["publication_year"],
        url=x["id"],
        source="OpenAlex",
        doi=doi(x.get("doi")),
        authors=[a["author"]["display_name"] for a in x["authorships"]],
        refs=[r.split("/")[-1] for r in x["referenced_works"]],
        citations=x["cited_by_count"],
        abstract=" ".join(
            w
            for _, w in sorted((i, w) for w, indices in words.items() for i in indices)
        ),
    )


def parse(source, r):
    if source == "arxiv":
        for e in ET.fromstring(r.content).findall("{*}entry"):

            def field(k):
                return (e.findtext("{*}" + k) or "").strip()

            yield Paper(
                id=field("id").split("/abs/")[-1],
                url=field("id"),
                title=field("title"),
                year=int(field("published")[:4]),
                doi=doi(field("doi")),
                authors=[a.text for a in e.findall("{*}author/{*}name")],
                abstract=field("summary"),
                source=source,
            )
    elif source == "openalex":
        for x in r.json()["results"]:
            if x.get("title") and x.get("publication_year"):
                yield alex(x)
    elif source == "crossref":
        for x in r.json()["message"]["items"]:
            if x.get("title") and x.get("published"):
                yield Paper(
                    id=doi(x["DOI"]),
                    doi=doi(x["DOI"]),
                    url=x["URL"],
                    title=x["title"][0],
                    year=x["published"]["date-parts"][0][0],
                    authors=[a.get("family", "") for a in x.get("author", [])],
                    refs=[
                        doi(a["DOI"]) for a in x.get("reference", []) if a.get("DOI")
                    ],
                    citations=x.get("is-referenced-by-count", 0),
                    abstract=re.sub("<[^>]+>", "", x.get("abstract", "")),
                    source=source,
                )
    else:
        for x in r.json()["data"]:
            if x.get("year") and x.get("title"):
                yield Paper(
                    id=x["paperId"],
                    title=x["title"],
                    url=x["url"],
                    year=x["year"],
                    authors=[a["name"] for a in x["authors"]],
                    refs=[a["paperId"] for a in x["references"] if a.get("paperId")],
                    doi=doi(x["externalIds"].get("DOI")),
                    citations=x["citationCount"],
                    abstract=x.get("abstract") or "",
                    source=source,
                )


def continuation(source, r, cursor):
    if source == "openalex":
        return r.json().get("meta", {}).get("next_cursor")
    if source == "semantic":
        return r.json().get("next")
    if source == "crossref":
        msg = r.json()["message"]
        return msg.get("next-cursor") if len(msg["items"]) >= 20 else None
    count = len(ET.fromstring(r.content).findall("{*}entry"))
    return int(cursor or 0) + count if count >= 100 else None


async def fetch_page(source, q, since, retain=False, cursor=None):
    url, params = {
        "arxiv": (
            "https://export.arxiv.org/api/query",
            dict(
                search_query=f"all:{q} AND submittedDate:[{since}01010000 TO 209912312359]",
                max_results=100,
                sortBy="submittedDate",
            ),
        ),
        "crossref": (
            "https://api.crossref.org/works",
            {"query.title": q, "filter": f"from-pub-date:{since}-01-01", "rows": 20},
        ),
        "semantic": (
            "https://api.semanticscholar.org/graph/v1/paper/search",
            dict(
                query=q,
                year=f"{since}-",
                limit=20,
                fields="title,year,url,externalIds,abstract,authors,references,citationCount",
            ),
        ),
        "openalex": (
            "https://api.openalex.org/works",
            dict(search=q, filter=f"from_publication_date:{since}-01-01", per_page=20),
        ),
    }[source]
    if source in ("openalex", "crossref"):
        params["cursor"] = cursor or "*"
    else:
        params["start" if source == "arxiv" else "offset"] = cursor or 0
    h = {"User-Agent": os.environ["CONTACT_AGENT"]}
    if source == "semantic" and os.getenv("S2_KEY"):
        h["x-api-key"] = os.environ["S2_KEY"]
    if source == "openalex" and os.getenv("OPENALEX_KEY"):
        params["api_key"] = os.environ["OPENALEX_KEY"]
    async with httpx.AsyncClient(timeout=35, headers=h) as client:
        delay = 4
        for i in range(4):
            await asyncio.sleep(delay)
            try:
                r = await client.get(url, params=params)
                if r.status_code == 429 or r.status_code >= 500:
                    from email.utils import parsedate_to_datetime

                    wait = r.headers.get("Retry-After", "0")
                    pause = (
                        int(wait)
                        if wait.isdigit()
                        else (
                            parsedate_to_datetime(wait) - datetime.now(timezone.utc)
                        ).total_seconds()
                    )
                    delay = max(delay * 2, pause)
                    if delay > 120:
                        raise RuntimeError(f"{source} retry deferred")
                    continue
                if r.is_error:
                    raise RuntimeError(f"{source} HTTP {r.status_code}")
                return [
                    x if retain else x.model_copy(update={"abstract": ""})
                    for x in parse(source, r)
                ], continuation(source, r, cursor)
            except httpx.TransportError:
                delay *= 2
        raise RuntimeError(source + " retry budget exhausted")


async def fetch(source, q, since, retain=False):
    return (await fetch_page(source, q, since, retain))[0]


async def synchronize(
    store, source, query, since, pages=1, retain=False, restart=False
):
    key = json.dumps([source, query, since, retain])
    cursor = None if restart else store.cursor(key)
    count = 0
    for _ in range(pages):
        rows, next_cursor = await fetch_page(source, query, since, retain, cursor)
        store.save(rows, (key, next_cursor))
        count += len(rows)
        if next_cursor is None:
            break
        cursor = next_cursor
    return dict(
        source=source,
        processed=count,
        more=cursor is not None and next_cursor is not None,
    )


meta = MetaData()
sync_state = Table(
    "sync_state",
    meta,
    Column("key", String, primary_key=True),
    Column("position", JSON),
)
docs = Table(
    "documents", meta, Column("key", String, primary_key=True), Column("records", JSON)
)


class Store:
    def __init__(self, url=None):
        self.db = create_engine(url or os.getenv("DATABASE_URL", "sqlite:///papers.db"))
        meta.create_all(self.db)

    def cursor(self, key):
        with Session(self.db) as s:
            return s.scalar(
                select(sync_state.c.position).where(sync_state.c.key == key)
            )

    def save(self, rows, checkpoint=None):
        with Session(self.db) as s, s.begin():
            for p in rows:
                key = p.doi or p.source + ":" + p.id
                old = s.scalar(select(docs.c.records).where(docs.c.key == key))
                previous = (old or {}).get(p.source, {})
                if previous.get("abstract") and not p.abstract:
                    p = p.model_copy(update={"abstract": previous["abstract"]})
                if previous.get("fulltext") and not p.fulltext:
                    p = p.model_copy(
                        update={
                            k: previous[k]
                            for k in ("fulltext", "text_sha256", "license")
                        }
                    )
                value = {**(old or {}), p.source: p.model_dump()}
                s.execute(
                    docs.update().where(docs.c.key == key).values(records=value)
                    if old
                    else docs.insert().values(key=key, records=value)
                )

            if checkpoint:
                key, position = checkpoint
                s.execute(sync_state.delete().where(sync_state.c.key == key))
                s.execute(sync_state.insert().values(key=key, position=position))

    def read(self):
        with Session(self.db) as s:
            return [
                Paper(
                    **max(
                        row.values(),
                        key=lambda p: (
                            len(p.get("fulltext", "")),
                            len(p["abstract"]),
                            len(p["refs"]),
                            p["id"],
                        ),
                    )
                )
                for row in s.scalars(select(docs.c.records).order_by(docs.c.key))
            ]


def sample():
    return [Paper(**x) for x in json.loads(Path("data/papers.json").read_text())]


if __name__ == "__main__":
    import argparse

    a = argparse.ArgumentParser()
    a.add_argument("query")
    a.add_argument("--since", type=int, required=True)
    a.add_argument("--rights-cleared-abstracts", action="store_true")
    sources = ["openalex", "crossref", "semantic", "arxiv"]
    a.add_argument("--sources", nargs="+", choices=sources, default=sources)
    a.add_argument("--pages", type=int, default=1)
    a.add_argument("--restart", action="store_true")
    args = a.parse_args()
    if args.pages < 1:
        a.error("pages must be positive")

    async def sync():
        store = Store()

        async def one(source):
            try:
                return await synchronize(
                    store,
                    source,
                    args.query,
                    args.since,
                    args.pages,
                    args.rights_cleared_abstracts,
                    args.restart,
                )
            except Exception as exc:
                return dict(
                    source=source,
                    error=str(exc)
                    if isinstance(exc, RuntimeError)
                    else type(exc).__name__,
                )

        outcomes = await asyncio.gather(*(one(s) for s in dict.fromkeys(args.sources)))
        print(json.dumps(outcomes))
        if any("error" in o for o in outcomes):
            raise SystemExit(1)

    asyncio.run(sync())

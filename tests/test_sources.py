import httpx

from eureka.ingest import parse


def test_sources():
    payloads = {
        "arxiv": httpx.Response(
            200,
            text='<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>https://arxiv.org/abs/1234</id><title>Example</title><published>2020-01-01</published></entry></feed>',
        ),
        "semantic": httpx.Response(
            200,
            json={
                "data": [
                    dict(
                        paperId="s1",
                        url="https://example.org",
                        title="Example",
                        year=2020,
                        authors=[],
                        references=[],
                        externalIds={},
                        citationCount=0,
                    )
                ]
            },
        ),
        "crossref": httpx.Response(
            200,
            json={
                "message": {
                    "items": [
                        {
                            "title": ["Example"],
                            "DOI": "10.1/EX",
                            "URL": "https://example.org",
                            "published": {"date-parts": [[2020]]},
                        }
                    ]
                }
            },
        ),
        "openalex": httpx.Response(
            200,
            json={
                "results": [
                    dict(
                        id="https://openalex.org/W1",
                        title="Example",
                        publication_year=2020,
                        authorships=[],
                        referenced_works=[],
                        cited_by_count=0,
                        abstract_inverted_index={"B": [1], "A": [0]},
                    )
                ]
            },
        ),
    }
    for source, r in payloads.items():
        paper = next(parse(source, r))
        assert paper.year == 2020
        if source == "openalex":
            assert paper.abstract == "A B"


def test_cursor_recovery(tmp_path, monkeypatch):
    import asyncio

    import pytest

    from eureka import ingest

    db = "sqlite:///" + str(tmp_path / "cursor.db")
    calls = []

    async def page(source, q, since, retain, cursor):
        calls.append(cursor)
        if len(calls) == 2:
            raise RuntimeError("interrupted")
        return (
            ([ingest.sample()[0]], "next")
            if cursor is None
            else ([ingest.sample()[1]], None)
        )

    monkeypatch.setattr(ingest, "fetch_page", page)
    with pytest.raises(RuntimeError):
        asyncio.run(ingest.synchronize(ingest.Store(db), "openalex", "test", 2022, 2))
    store = ingest.Store(db)
    asyncio.run(ingest.synchronize(store, "openalex", "test", 2022))
    assert calls == [None, "next", "next"] and len(store.read()) == 2

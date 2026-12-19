import json
from pathlib import Path
from urllib.parse import urlsplit


def test_public_atlas_only_contains_frozen_evidence():
    atlas = json.loads(Path("docs/atlas.json").read_text())
    assert set(atlas) == {"papers", "terms", "leads", "edges", "nodes"}
    expected = {
        p["id"]: p
        for name in ("papers", "arxiv")
        for p in json.loads(Path(f"data/{name}.json").read_text())
    }
    assert {p["id"] for p in atlas["papers"]} == set(expected)
    for p in atlas["papers"]:
        assert set(p) == {"id", "title", "year", "url", "topics", "references"}
        assert all(expected[p["id"]][k] == p[k] for k in ("title", "url", "year"))
        assert urlsplit(p["url"]).hostname in ("arxiv.org", "openalex.org")
        assert set(p["references"]) <= expected.keys()
    for lead in atlas["leads"]:
        assert (
            all(lead["sources"])
            and set(sum(lead["sources"], []) + lead["joint"]) <= expected.keys()
        )

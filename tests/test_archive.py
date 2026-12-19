from fastapi.testclient import TestClient
import pytest
from eureka import api, archive
from ops.archive import publish, select_rows


def test_archive(tmp_path, monkeypatch):
    path = tmp_path / "data.db"
    monkeypatch.setattr(api, "archive_path", path)
    auth = {"Authorization": "Bearer test-reader"}
    client = TestClient(api.app)
    assert client.get("/archive").status_code == 401
    assert client.get("/archive", headers=auth).status_code == 503
    papers = {i: (f"Graph study {i}", 2000 + i) for i in range(1, 23)}
    publish(path, papers, [(1, 2), (1, 2), (1, 1), (2, 3), (2, 99)], {})
    assert archive.info(path) == dict(papers=22, citations=2)

    def get(**params):
        response = client.get("/archive", headers=auth, params=params)
        assert response.status_code == 200
        return response.json()

    assert get()["more"] and len(get(offset=20)["items"]) == 2
    assert get(q='Graph "2"', paper=1)["items"][0]["incoming"] == 1
    assert get(paper=2, direction="citations")["items"][0]["id"] == 1
    assert not get(q='" OR *')["items"]
    assert client.get("/archive?offset=-1", headers=auth).status_code == 422
    with pytest.raises(ValueError):
        publish(path, papers, [], {})
    assert archive.info(path)["citations"] == 2


def test_sample():
    rows = [(1, "Graph! ", 2019), (2, "graph", 2019), (3, "Study", 2020)]
    assert select_rows(rows, 2) == select_rows(reversed(rows), 2)
    with pytest.raises(ValueError):
        select_rows(rows, 3)

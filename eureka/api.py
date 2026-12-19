import hashlib
import json
import os
import secrets
import threading
import time
from collections import Counter, deque
from pathlib import Path
from typing import Literal
from uuid import UUID, uuid4

import networkx as nx
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, Response
from prometheus_client import Histogram, generate_latest
from pydantic import BaseModel, Field
from rdflib import OWL, RDF, RDFS, Graph
from redis import Redis

from . import archive
from .agents import execute, workflow
from .discovery import gaps
from .experiments import Trial, record
from .graph import E, Knowledge
from .jobs import JobQueue
from .ingest import Store, sample
from .search import Index
from .verify import Claim, screen, verify

state = Path(os.environ.get("EUREKA_STATE", "state"))
state.mkdir(exist_ok=True)
store = Store()
if not store.read():
    store.save(sample())
    if os.getenv("EXPANDED_CORPUS") == "1":
        from .ingest import Paper

        store.save(
            [Paper(**d) for d in json.loads(Path("data/arxiv.json").read_text())]
        )
k = Knowledge(store.read(), ner=os.getenv("NER_MODEL"))
version = k.snapshot(state).stem
index = Index(k, os.getenv("ENCODER") == "specter")
if os.getenv("QDRANT_URL"):
    index.publish(os.environ["QDRANT_URL"])
if os.getenv("NEO4J_URL"):
    index.use_graph(os.environ["NEO4J_URL"], k.publish(os.environ["NEO4J_URL"]))
flow = workflow(index, state / "agents.db")
leads = gaps(
    index,
    json.loads(
        Path("results/scores.json").read_text(),
        object_pairs_hook=lambda items: {
            tuple(key.split("|")): value for key, value in items
        },
    )
    if os.getenv("USE_PILOT_SCORES") == "1"
    else None,
)
app = FastAPI(title="EUREKA", version="0.1")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_headers=["Authorization", "Content-Type"],
    allow_methods=["GET", "POST"],
)
lock = threading.RLock()
timings = Histogram("eureka_http_seconds", "Request latency", ["route", "code"])
windows = {}
cache = (
    Redis.from_url(os.environ["REDIS_URL"], socket_timeout=2)
    if os.getenv("REDIS_URL")
    else None
)


@app.middleware("http")
async def monitor(request, call_next):
    start = time.monotonic()
    trace = uuid4().hex
    if request.headers.get("transfer-encoding"):
        return Response(status_code=411)
    length = request.headers.get("content-length", "0")
    if not length.isdigit() or len(length) > 10 or int(length) > 32000:
        return Response(status_code=413)
    response = await call_next(request)
    route = getattr(request.scope.get("route"), "path", "unknown")
    timings.labels(route, str(response.status_code)).observe(time.monotonic() - start)
    response.headers["X-Request-ID"] = trace
    with (state / "audit.jsonl").open("a") as f:
        f.write(
            json.dumps(
                dict(
                    time=time.time(),
                    request=trace,
                    path=route,
                    status=response.status_code,
                    role=getattr(request.state, "role", "anonymous"),
                    method=request.method,
                )
            )
            + "\n"
        )
    return response


def auth(request: Request, authorization: str = Header("")):
    for role in ["editor", "reader"]:
        secret = os.getenv(role.upper() + "_KEY")
        if secret and secrets.compare_digest(
            authorization.encode(), ("Bearer " + secret).encode()
        ):
            request.state.role = role
            with lock:
                q = windows.setdefault(role, deque())
                now = time.monotonic()
                while q and now - q[0] > 60:
                    q.popleft()
                if len(q) >= 600:
                    raise HTTPException(429)
                q.append(now)
            return role
    raise HTTPException(401, "Enter a valid workspace key")


def edit(role=Depends(auth)):
    if role != "editor":
        raise HTTPException(403, "Editor required")


@app.get("/metrics")
def metrics(role=Depends(auth)):
    return PlainTextResponse(generate_latest())


@app.get("/search")
def search(
    q: str = Query(min_length=1, max_length=250),
    mode: Literal["hybrid", "bm25", "vector", "fusion"] = "hybrid",
    role=Depends(auth),
):
    cache_key = (
        "search:"
        + hashlib.sha256(
            json.dumps([version, index.neural, os.getenv("RERANKER"), q, mode]).encode()
        ).hexdigest()
    )
    raw = cache.get(cache_key) if cache else None
    if raw is None:
        hits = index.search(q, mode, 25)
        if cache:
            cache.setex(cache_key, 300, json.dumps(hits))
    else:
        hits = json.loads(raw)
    return dict(
        hits=hits,
        answer=[
            dict(claim="Indexed title: " + h["excerpt"], source=h["url"])
            for h in hits[:3]
        ],
    )


archive_path = Path(os.getenv("ARCHIVE_PATH", state / "ogb" / "archive.db"))


@app.get("/archive")
def library(
    q: str = Query("", max_length=160),
    paper: int | None = Query(None, gt=0, le=2**53 - 1),
    direction: Literal["references", "citations"] = "references",
    offset: int = Query(0, ge=0, le=50000),
    role=Depends(auth),
):
    if not archive_path.is_file():
        raise HTTPException(503, "Archive unavailable")
    return archive.browse(archive_path, q, paper, direction, offset)


@app.get("/workspace")
def workspace(role=Depends(auth)):
    return dict(
        role=role,
        archive=archive.info(archive_path) if archive_path.is_file() else None,
        execution_enabled=os.getenv("ENABLE_CORA") == "1" and role == "editor",
        version=version,
        encoder="SPECTER2" if index.neural else "LSA",
        papers=[
            p.model_dump(exclude={"abstract", "refs", "fulltext"}) for p in k.p.values()
        ],
        edges=[
            (a, b, r) for a, b, r in k.g.edges(keys=True) if r in ("CITES", "MENTIONS")
        ],
        topics=Counter(x for t in k.topics.values() for x in t),
        centrality=nx.pagerank(k.cites),
        nodes=len(k.g),
        relations=k.g.number_of_edges(),
        abstracts=sum(bool(p.abstract) for p in k.p.values()),
        gaps=leads,
        conflicts=screen(k),
        experiments=json.loads(Path("results/links.json").read_text())["runs"],
        pilot_cora=json.loads(Path("results/cora.json").read_text()),
        trials=[
            json.loads(x) for x in (state / "trials.jsonl").read_text().splitlines()
        ]
        if (state / "trials.jsonl").exists()
        else [],
    )


@app.get("/papers/{pid:path}")
def paper(pid: str, role=Depends(auth)):
    if pid not in k.p:
        raise HTTPException(404)
    return dict(
        paper=k.p[pid].model_dump(exclude={"fulltext"}),
        relations=[dict(target=b, **d) for _, b, d in k.g.out_edges(pid, data=True)],
    )


@app.post("/verify")
def check(c: Claim, hypothesis: str = Query("", max_length=1000), role=Depends(auth)):
    return verify(k, c, hypothesis, os.getenv("NLI_MODEL"))


@app.post("/runs")
def start(candidate: int = Query(ge=0), _=Depends(edit)):
    if candidate >= len(leads):
        raise HTTPException(404)
    with lock:
        return execute(flow, str(uuid4()), leads[candidate])


@app.get("/runs/{run}")
def status(run: UUID, role=Depends(auth)):
    marker = state / (str(run) + ".status")
    current = execute(flow, str(run))
    progress = jobs.status(str(run))
    if progress:
        current["job"] = progress
    elif marker.exists():
        current["job"] = marker.read_text()
    elif not current.get("gap"):
        raise HTTPException(404)
    return current


@app.post("/runs/{run}")
def decide(run: UUID, approve: bool, _=Depends(edit)):
    with lock:
        try:
            return execute(flow, str(run), approve=approve)
        except ValueError as err:
            raise HTTPException(409, str(err))


@app.post("/runs/{run}/results")
def results(run: UUID, trial: Trial, _=Depends(edit)):
    with lock:
        try:
            return record(execute(flow, str(run)), trial, state)
        except ValueError as err:
            raise HTTPException(422, str(err))


@app.get("/runs/{run}/report")
def export(run: UUID, role=Depends(auth)):
    report = execute(flow, str(run)).get("report")
    if not report:
        raise HTTPException(409)
    return PlainTextResponse(
        report, headers={"Content-Disposition": "attachment; filename=report.txt"}
    )


class Expansion(BaseModel):
    name: str = Field(pattern="^[A-Z][a-zA-Z]{1,50}$")
    parent: str = Field(pattern="^[A-Z][a-zA-Z]{1,50}$")


def schema():
    g = Graph().parse("ontology/core.ttl")
    if (state / "extensions.ttl").exists():
        g.parse(state / "extensions.ttl")
    return g


@app.get("/ontology")
def ontology(role=Depends(auth)):
    g = schema()
    return dict(
        classes=sorted(str(x).split("/")[-1] for x in g.subjects(RDF.type, OWL.Class)),
        ttl=g.serialize(format="turtle"),
    )


@app.post("/ontology")
def expand(x: Expansion, approve: bool = False, _=Depends(edit)):
    with lock:
        g = schema()
        if (E[x.parent], RDF.type, OWL.Class) not in g or any(
            g.triples((E[x.name], None, None))
        ):
            raise HTTPException(422, "Use a new class and an existing parent")
        g.add((E[x.name], RDF.type, OWL.Class))
        g.add((E[x.name], RDFS.subClassOf, E[x.parent]))
        ttl = g.serialize(format="turtle")
        if approve:
            (state / f"{uuid4()}.ttl").write_text(ttl)
            (state / "extensions.ttl").write_text(ttl)
        return dict(ttl=ttl)


class Rating(BaseModel):
    reviewer: str = Field(pattern=r"^[\w-]{2,40}$")
    novelty: int = Field(ge=1, le=5)
    evidence: int = Field(ge=1, le=5)
    testability: int = Field(ge=1, le=5)
    rationale: str = Field(min_length=10, max_length=2000)


def reviews():
    path = state / "reviews.json"
    return json.loads(path.read_text()) if path.exists() else {}


@app.post("/runs/{run}/reviews")
def review(run: UUID, rating: Rating, _=Depends(edit)):
    with lock:
        item = execute(flow, str(run))
        if "proposal" not in item:
            raise HTTPException(404)
        all_reviews = reviews()
        all_reviews.setdefault(str(run), {})[rating.reviewer] = dict(
            **rating.model_dump(),
            question=item["proposal"]["question"],
            timestamp=time.time(),
        )
        temp = state / "reviews.tmp"
        temp.write_text(json.dumps(all_reviews, indent=2))
        temp.replace(state / "reviews.json")
        return dict(ratings=len(all_reviews[str(run)]))


@app.get("/reviews")
def ratings(role=Depends(auth)):
    return reviews()


execution_lock = threading.Lock()


@app.post("/runs/{run}/execute")
def launch(run: UUID, approve_execution: bool = False, _=Depends(edit)):
    import subprocess

    from .sandbox import execute_trial

    if not approve_execution:
        raise HTTPException(409, "Confirm separate execution approval")
    if not execution_lock.acquire(blocking=False):
        raise HTTPException(429, "One experiment at a time")
    try:
        item = execute(flow, str(run))
        return execute_trial(item, approve_execution, state)
    except ValueError as e:
        raise HTTPException(409, str(e))
    except (OSError, subprocess.SubprocessError):
        raise HTTPException(503, "Sandbox or benchmark unavailable. No host fallback.")
    finally:
        execution_lock.release()


jobs = JobQueue(state / "jobs.db", flow, version)


@app.post("/jobs", status_code=202)
def enqueue(candidate: int = Query(ge=0), _=Depends(edit)):
    if candidate >= len(leads):
        raise HTTPException(404)
    try:
        return dict(thread=jobs.submit(leads[candidate]))
    except OverflowError as err:
        raise HTTPException(429, str(err))

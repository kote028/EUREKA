import sqlite3
from eureka.agents import workflow, execute
from eureka.jobs import JobQueue
from eureka.discovery import gaps
from eureka.ingest import sample
from eureka.graph import Knowledge
from eureka.search import Index


def test_interrupted_queue_preserves_approval(tmp_path):
    idx = Index(Knowledge(sample()))
    flow = workflow(idx, tmp_path / "checkpoints.db")
    path = tmp_path / "jobs.db"
    queue = JobQueue(path, flow, "snapshot")
    thread = queue.submit(gaps(idx)[0])
    queue.pool.shutdown()
    before = execute(flow, thread)
    assert before["pending"] and queue.status(thread) == "ready"
    with sqlite3.connect(path) as db:
        db.execute("UPDATE jobs SET status='running'")
    recovered = JobQueue(path, flow, "snapshot")
    recovered.pool.shutdown()
    assert recovered.status(thread) == "ready"
    assert execute(flow, thread) == before
    assert execute(flow, thread, approve=False)["decision"] == "declined"


def test_changed_graph_rejects_old_jobs(tmp_path):
    path = tmp_path / "jobs.db"
    jobs = JobQueue(path, None, "first")
    jobs.pool.shutdown()
    with sqlite3.connect(path) as db:
        db.execute("INSERT INTO jobs VALUES('old','first','{}','queued',0)")
    recovered = JobQueue(path, None, "second")
    recovered.pool.shutdown()
    assert recovered.status("old") == "failed snapshot changed"

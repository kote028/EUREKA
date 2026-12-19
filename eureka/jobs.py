"""Durable, bounded single-worker queue. One process owns each state directory."""

import json
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from uuid import uuid4

from .agents import execute


class JobQueue:
    def __init__(self, path, flow, version):
        self.path = path
        self.flow = flow
        self.version = version
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.lock = threading.Lock()
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS jobs (
              thread TEXT PRIMARY KEY, version TEXT, gap TEXT, status TEXT, created REAL
            )""")
            db.execute(
                """UPDATE jobs SET status='failed snapshot changed'
            WHERE status IN ('queued','running') AND version!=?""",
                (version,),
            )
            lost = db.execute(
                "SELECT thread FROM jobs WHERE status IN ('queued','running') ORDER BY created"
            ).fetchall()
        for (thread,) in lost:
            self.pool.submit(self._work, thread)

    def submit(self, gap):
        thread = str(uuid4())
        with self.lock:
            with closing(sqlite3.connect(self.path)) as db, db:
                if (
                    db.execute(
                        "SELECT COUNT(*) FROM jobs WHERE status IN ('queued','running')"
                    ).fetchone()[0]
                    >= 4
                ):
                    raise OverflowError("Review queue is full")
                db.execute(
                    "INSERT INTO jobs VALUES (?,?,?,?,?)",
                    (thread, self.version, json.dumps(gap), "queued", time.time()),
                )
            self.pool.submit(self._work, thread)
        return thread

    def status(self, thread):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute(
                "SELECT status FROM jobs WHERE thread=?", (thread,)
            ).fetchone()
            return row[0] if row else None

    def _work(self, thread):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE jobs SET status='running' WHERE thread=?", (thread,))
            gap = json.loads(
                db.execute("SELECT gap FROM jobs WHERE thread=?", (thread,)).fetchone()[
                    0
                ]
            )
        try:
            execute(self.flow, thread, gap=gap, recover=True)
            status = "ready"
        except Exception as exc:
            status = "failed " + type(exc).__name__
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE jobs SET status=? WHERE thread=?", (status, thread))

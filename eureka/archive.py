"""Read-only title search and citation neighborhoods in an atomic SQLite snapshot."""

import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

SOURCE = "https://ogb.stanford.edu/docs/nodeprop/#ogbn-arxiv"


def connect(path: Path):
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
    db.row_factory = sqlite3.Row
    return db


def info(path):
    with closing(connect(path)) as db:
        return json.loads(db.execute("SELECT manifest FROM metadata").fetchone()[0])


def browse(path, q="", paper=None, direction="references", offset=0, limit=20):
    terms = re.findall(r"\w+", q)[:12]
    params = []
    join = ""
    where = ""
    order = "p.year DESC,p.id"
    if paper is not None:
        a, b = ("src", "dst") if direction == "references" else ("dst", "src")
        join = f"JOIN edges e ON p.id=e.{b}"
        where = f"WHERE e.{a}=?"
        params.append(paper)
    if terms:
        join += " JOIN titles ON titles.rowid=p.id"
        where += (" AND " if where else "WHERE ") + "titles MATCH ?"
        params.append(" AND ".join(f'"{t}"' for t in terms))
        order = "titles.rank,p.id"
    elif q.strip():
        return dict(items=[], more=False)
    with closing(connect(path)) as db:
        rows = db.execute(
            f"""SELECT p.* FROM papers p {join} {where}
             ORDER BY {order} LIMIT ? OFFSET ?""",
            [*params, limit + 1, offset],
        ).fetchall()
        return dict(items=[dict(r) for r in rows[:limit]], more=len(rows) > limit)

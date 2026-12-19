"""Deterministic sample without replacement, preserving induced citation edges."""

import csv
import gzip
import hashlib
import io
import json
import os
import re
import sqlite3
import tarfile
import tempfile
import time
import zipfile
from contextlib import closing
from pathlib import Path
from eureka.archive import SOURCE

ROOT = Path("state/ogb")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def records(archive, name):
    with archive.open("arxiv/" + name + ".csv.gz") as handle:
        with gzip.open(handle, "rt") as stream:
            yield from csv.reader(stream)


def titles(path):
    with tarfile.open(path, "r:gz") as tar:
        for member in tar:
            if member.isfile() and member.name.endswith("titleabs.tsv"):
                with io.TextIOWrapper(
                    tar.extractfile(member), encoding="utf-8"
                ) as stream:
                    for line in stream:
                        parts = line.split("\t", 2)
                        if len(parts) >= 2 and parts[0].isdigit():
                            yield int(parts[0]), parts[1].strip()
                return
    raise ValueError("missing title data")


def select_rows(rows, n):
    seen = set()
    chosen = {}
    for mid, title, year in sorted(
        rows, key=lambda r: hashlib.sha256(str(r[0]).encode()).digest()
    ):
        key = re.sub(r"\W+", " ", title.casefold()).strip()
        if key and key not in seen and mid not in chosen and 1900 <= year <= 2020:
            seen.add(key)
            chosen[mid] = (title, year)
            if len(chosen) == n:
                return chosen
    raise ValueError("insufficient unique records")


def publish(path, chosen, edges, manifest):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staging = Path(tmp) / "archive.db"
        with closing(sqlite3.connect(staging)) as db, db:
            db.executescript("""
            PRAGMA foreign_keys=ON;
            CREATE TABLE papers(id INTEGER PRIMARY KEY,title TEXT NOT NULL,year INTEGER NOT NULL,
                outgoing INTEGER DEFAULT 0,incoming INTEGER DEFAULT 0);
            CREATE INDEX chronological ON papers(year DESC,id);
            CREATE TABLE edges(src INTEGER REFERENCES papers,dst INTEGER REFERENCES papers,
                PRIMARY KEY(src,dst)) WITHOUT ROWID;
            CREATE INDEX reverse ON edges(dst,src);
            CREATE VIRTUAL TABLE titles USING fts5(title,content='papers',content_rowid='id');
            CREATE TABLE metadata(manifest TEXT NOT NULL);
            """)
            db.executemany(
                "INSERT INTO papers(id,title,year) VALUES(?,?,?)",
                ((m, *v) for m, v in chosen.items()),
            )
            db.executemany(
                "INSERT OR IGNORE INTO edges VALUES(?,?)",
                ((a, b) for a, b in edges if a in chosen and b in chosen and a != b),
            )
            db.execute(
                "UPDATE papers SET outgoing=(SELECT count(*) FROM edges WHERE src=id),incoming=(SELECT count(*) FROM edges WHERE dst=id)"
            )
            db.execute("INSERT INTO titles(titles) VALUES('rebuild')")
            db.execute("INSERT INTO titles(titles,rank) VALUES('integrity-check',1)")
            manifest = dict(
                manifest,
                papers=len(chosen),
                citations=db.execute("SELECT count(*) FROM edges").fetchone()[0],
            )
            db.execute("INSERT INTO metadata VALUES(?)", (json.dumps(manifest),))
            db.execute("ANALYZE")
            if (
                not manifest["citations"]
                or db.execute("PRAGMA foreign_key_check").fetchone()
                or db.execute("PRAGMA integrity_check").fetchone()[0] != "ok"
            ):
                raise ValueError("invalid graph")
        os.replace(staging, path)
    return manifest


def main():
    start = time.monotonic()
    files = [ROOT / "arxiv.zip", ROOT / "titleabs.tsv.gz"]
    hashes = {p.name: digest(p) for p in files}
    with zipfile.ZipFile(files[0]) as archive:
        mapping = records(archive, "mapping/nodeidx2paperid")
        next(mapping)
        ids = {int(i): int(m) for i, m in mapping}
        years = {
            ids[i]: int(y) for i, (y,) in enumerate(records(archive, "raw/node_year"))
        }
        chosen = select_rows(
            ((m, t, years[m]) for m, t in titles(files[1]) if m in years), 50000
        )
        edges = ((ids[int(a)], ids[int(b)]) for a, b in records(archive, "raw/edge"))
        result = publish(
            ROOT / "archive.db",
            chosen,
            edges,
            dict(source=SOURCE, sha256=hashes, license="ODC-BY", dataset="ogbn-arxiv"),
        )
    print(
        json.dumps(
            dict(
                result,
                seconds=time.monotonic() - start,
                bytes=(ROOT / "archive.db").stat().st_size,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

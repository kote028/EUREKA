"""Attach rights-cleared plain text from disk without fetching publisher content."""

import hashlib
from pathlib import Path

from .ingest import Store


def attach(store, pid, path, license_uri):
    if not license_uri.startswith("https://"):
        raise ValueError("Record a license URL")
    if path.stat().st_size > 2_000_000:
        raise ValueError("Text exceeds local limit")
    p = next((x for x in store.read() if x.id == pid), None)
    if not p:
        raise ValueError("Unknown paper")
    content = path.read_text(encoding="utf-8").strip()
    if not content:
        raise ValueError("No text")
    p.fulltext = content
    p.license = license_uri
    p.text_sha256 = hashlib.sha256(content.encode()).hexdigest()
    store.save([p])
    return p.text_sha256


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("paper_id")
    parser.add_argument("path", type=Path)
    parser.add_argument("--license-url", required=True)
    a = parser.parse_args()
    print(attach(Store(), a.paper_id, a.path, a.license_url))

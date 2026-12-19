"""Content-addressed derived artifacts, private to one local workspace."""

import hashlib
import json
import os
import tempfile
from pathlib import Path

import numpy as np


def cached(kind, identity, compute):
    location = os.getenv("FEATURE_CACHE")
    if not location:
        return compute()
    root = Path(location)
    root.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(Path("ops/models.json").read_bytes())
    digest.update(json.dumps(identity, ensure_ascii=False).encode())
    target = root / (kind + "-" + digest.hexdigest())
    if target.exists():
        if kind == "vectors":
            return np.load(target, allow_pickle=False)
        return json.loads(target.read_text())
    value = compute()
    with tempfile.NamedTemporaryFile(dir=root, delete=False) as f:
        if kind == "vectors":
            np.save(f, value, allow_pickle=False)
        else:
            f.write(json.dumps(value).encode())
    os.replace(f.name, target)
    return value

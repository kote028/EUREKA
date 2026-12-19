"""Fail closed. Neither generated code nor user paths are accepted."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from .discovery import design
from .experiments import Trial, record


def execute_trial(run, approved, folder="state"):
    if not approved or run.get("decision") != "approved":
        raise ValueError("Separate experiment approval required")
    if run.get("plan") != design(
        {"method": "attention", "task": "node classification"}
    ):
        raise ValueError("Only the fixed Cora protocol can run")
    if os.getenv("ENABLE_CORA") != "1":
        raise ValueError("Local execution disabled")
    expected = json.loads(Path("ops/cora.json").read_text())
    root = Path("state/cora").resolve()
    files = []
    for name in ("cora.content", "cora.cites"):
        path = root / name
        if (
            path.is_symlink()
            or hashlib.sha256(path.read_bytes()).hexdigest() != expected[name]
        ):
            raise ValueError("Benchmark digest mismatch")
        files.extend(["--ro-bind", str(path), "/corpus/" + name])
    base = sys.base_prefix
    env = sys.prefix
    command = [
        "prlimit",
        "--cpu=100",
        "--as=6442450944",
        "--nofile=256",
        "--fsize=10485760",
        "--",
        "bwrap",
        "--die-with-parent",
        "--new-session",
        "--unshare-all",
        "--cap-drop",
        "ALL",
        "--clearenv",
        "--ro-bind",
        "/usr",
        "/usr",
        "--symlink",
        "usr/lib",
        "/lib",
        "--symlink",
        "usr/lib",
        "/lib64",
        "--symlink",
        "usr/bin",
        "/bin",
        "--ro-bind",
        base,
        base,
        "--ro-bind",
        base,
        str(Path(os.readlink(sys.executable)).parent.parent),
        "--ro-bind",
        env,
        env,
        "--ro-bind",
        str(Path("ops/cora_worker.py").resolve()),
        "/worker.py",
        "--dev",
        "/dev",
        "--proc",
        "/proc",
        "--tmpfs",
        "/tmp",
        "--chdir",
        "/tmp",
        "--setenv",
        "USER",
        "scientist",
        "--setenv",
        "HOME",
        "/tmp",
        "--setenv",
        "OMP_NUM_THREADS",
        "1",
        "--setenv",
        "OPENBLAS_NUM_THREADS",
        "1",
        *files,
        "--",
        sys.executable,
        "-IB",
        "/worker.py",
    ]
    completed = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=120,
        check=True,
        env={"PATH": "/usr/bin:/bin"},
    )
    trial = Trial.model_validate_json(completed.stdout)
    return record(run, trial, folder, source="Isolated Cora benchmark")

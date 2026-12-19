"""Download only named artifacts from fixed model revisions."""

import hashlib
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

checksums = json.loads(Path("ops/models.sha256.json").read_text())


def check(path, target):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != checksums[str(target)]:
            raise ValueError(f"Unexpected model file {path}")


def download(item):
    name, spec, file = item
    target = Path("state/models") / name / file
    if target.exists():
        check(target, target)
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://huggingface.co/{spec['repo']}/resolve/{spec['revision']}/{file}"
    part = target.with_suffix(target.suffix + ".part")
    subprocess.run(
        ["curl", "-fsSL", "--retry", "3", "--max-time", "1200", url, "-o", str(part)],
        check=True,
    )
    check(part, target)
    part.replace(target)
    print(target, flush=True)


if __name__ == "__main__":
    with ThreadPoolExecutor(6) as pool:
        list(
            pool.map(
                download,
                [
                    (name, spec, file)
                    for name, spec in json.load(open("ops/models.json")).items()
                    for file in spec["files"]
                ],
            )
        )

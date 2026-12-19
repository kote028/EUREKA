"""Copy an immutable archive between two locations after integrity checks."""

import argparse
import os
import shutil
import tempfile
from contextlib import closing
from pathlib import Path
from eureka.archive import connect, info, browse
from ops.archive import digest


def copy(source, target):
    if source.resolve() == target.resolve():
        raise ValueError("source and target must differ")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        staged = Path(tmp) / "snapshot.db"
        shutil.copyfile(source, staged)
        if digest(staged) != digest(source):
            raise ValueError("source changed during copy")
        meta = info(staged)
        with closing(connect(staged)) as db:
            if (
                db.execute("pragma integrity_check").fetchone()[0] != "ok"
                or db.execute("pragma foreign_key_check").fetchone()
                or db.execute("select count(*) from papers").fetchone()[0]
                != meta["papers"]
                or db.execute("select count(*) from edges").fetchone()[0]
                != meta["citations"]
                or not browse(staged, "learning")["items"]
            ):
                raise ValueError("invalid snapshot")
        os.replace(staged, target)
    return digest(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    print(copy(args.source, args.target))

"""Export one complete acquisition using the existing bounded bundle format."""

import argparse
import gzip
import json
import os
import tempfile
from pathlib import Path
from time import monotonic_ns

from nisayon.engine.contact_rules import require
from nisayon.engine.io import canonical_bytes, digest
from nisayon.qualification.bundle import _pack, _sha

from .plan import SCHEMA
from .review import derive, read


def export(folder, path):
    return export_checked(folder, path, schema=SCHEMA, derive=derive, read=read)


def export_checked(folder, path, *, schema, derive, read):
    """Share bounded transport while each study supplies its own interpretation."""
    started = monotonic_ns()
    payload = {}
    for file in folder.iterdir():
        require(
            file.is_file() and not file.is_symlink() and file.suffix == ".json", "unexpected file"
        )
        name = "evidence/" + file.name
        data = file.read_bytes()
        if name.endswith(".result.json"):
            name += ".gz"
            data = gzip.compress(data, compresslevel=3, mtime=0)
        payload[name] = data
    report = derive(payload)
    payload["assessment.json"] = canonical_bytes(report)
    index = {
        "schema": schema,
        "plan_sha256": digest(report["plan"]),
        "files": {k: {"sha256": _sha(v), "bytes": len(v)} for k, v in payload.items()},
    }
    data = _pack({"bundle.json": canonical_bytes(index), **payload})
    sha = _sha(data)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as root:
        temp = Path(root) / "packet.nisayon.zip"
        with temp.open("xb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        exported = monotonic_ns()
        read(temp, sha)
        os.link(temp, path)
    return {
        "sha256": sha,
        "bytes": len(data),
        "export_ns": exported - started,
        "review_ns": monotonic_ns() - exported,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    print(json.dumps(export(args.folder, args.archive)))

"""Run or export the exposed study, using fresh output directories for every attempt."""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from nisayon.engine.io import canonical_bytes, file_digest
from nisayon.engine.lift_regions import PROTOCOL, SCHEMA, _solve, review
from nisayon.qualification.bundle import _pack, _snapshot


def inputs(root):
    # Enrolled runs use the same evidence layout as the original transfer.
    # Never unlink a synchronization file or skip arbitrary hidden entries.
    if (root / "declaration").is_dir():
        from .review_transfer import collect

        def capture():
            lock = root / "declaration/.writer.lock"
            if root.is_symlink() or any(p.is_symlink() for p in root.rglob("*")):
                raise ValueError("unexpected link in enrolled evidence")
            if lock.exists() and (not lock.is_file() or lock.stat().st_size):
                raise ValueError("unexpected declaration lock")
            return collect(root)

        files = capture()
        if files != capture():
            raise ValueError("enrolled evidence changed during export")
        return files
    return {"evidence/" + k: v for k, v in _snapshot(root).items()}


def archive(files, report, protocol, schema):
    entries = {**files, "assessment.json": canonical_bytes(report)}
    index = {
        "schema": schema,
        "protocol_sha256": protocol,
        "files": {
            name: {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
            for name, data in entries.items()
        },
    }
    return _pack({**entries, "bundle.json": canonical_bytes(index)})


def run(root, assets):
    def phase(key, *extra):
        subprocess.run(
            [
                sys.executable,
                "-m",
                "examples.qualification.lift_threshold.native",
                key,
                str(root),
                "--assets",
                str(assets),
                *extra,
            ],
            check=True,
        )

    phase("cover")
    phase("challenge")
    provisional = _solve(inputs(root), False)
    choice = provisional["choice"]
    if choice is not None:
        phase("selected", "--threshold", repr(choice["first"]))


def export(root, out):
    data = inputs(root)
    result = _solve(data, True)
    payload = archive(data, result, PROTOCOL, SCHEMA)
    with out.open("xb") as stream:
        stream.write(payload)
    pin = file_digest(out)
    if review(out, expected_sha256=pin) != result:
        raise ValueError("recipient disagrees")
    return {"sha256": pin, "coverage": result["coverage"], "choice": result["choice"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--assets", type=Path)
    mode.add_argument("--export-only", action="store_true")
    args = parser.parse_args()
    if args.out.exists():
        parser.error("choose a new archive path")
    if args.assets is not None:
        run(args.root, args.assets)
    print(json.dumps(export(args.root, args.out), indent=2))


if __name__ == "__main__":
    main()

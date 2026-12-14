"""Export the quota controls against the two original, separately retained panels."""

import argparse
from pathlib import Path

from nisayon.engine import lift_budget as lb
from nisayon.engine.io import canonical_bytes, file_digest

from .run import archive, inputs


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("folder", type=Path)
    p.add_argument("--parent-sha256", required=True)
    args = p.parse_args()
    data = inputs(args.source.resolve())
    report = lb.assess(args.folder, data, args.parent_sha256)
    data["evidence/parent.json"] = canonical_bytes({"sha256": args.parent_sha256})
    path = args.folder / "quota.nisayon.zip"
    with path.open("xb") as f:
        f.write(archive(data, report, lb.CHALLENGE, lb.SCHEMA))
    pin = file_digest(path)
    if lb.review(args.folder, expected_sha256=pin) != report:
        raise ValueError("recipient verdict differs")
    print(pin)


if __name__ == "__main__":
    main()

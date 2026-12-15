"""Bind every planned start and measurement into a fresh local evidence directory."""

import argparse
import gzip
from pathlib import Path

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import canonical_bytes, decode_json, file_digest, write_json

from .audit import audit
from .contract import CASES, ORDER, sources


def read(path):
    return decode_json(path.read_bytes())


def retain(fixed, paced, out):
    out.mkdir(parents=True, exist_ok=False)
    index = {"trials": []}
    for path, name in [(fixed, "fixed"), (paced, "paced")]:
        plan = read(path / "plan.json")
        same(plan["sources"], sources(), "source changed")
        same(
            [plan["mode"], plan["order"]],
            [name, list(CASES) if name == "fixed" else ORDER],
            "wrong enrollment",
        )
        index[name] = plan
        index[name + "_wall_ns"] = read(path / "elapsed.json")["wall_ns"]
    require(
        set(p.name for p in fixed.iterdir())
        == {"plan.json", "elapsed.json", *(f"{c}.json" for c in CASES)},
        "unexpected or incomplete controls",
    )
    require(
        set(p.name for p in paced.iterdir())
        == {
            "plan.json",
            "elapsed.json",
            *(
                f"{i:02}.{suffix}"
                for i in range(len(ORDER))
                for suffix in ("json.gz", "start.json")
            ),
        },
        "unexpected or incomplete timed records",
    )
    controls = {case: read(fixed / f"{case}.json") for case in CASES}
    bundle = out / "fixed.json.gz"
    with bundle.open("xb") as f:
        f.write(gzip.compress(canonical_bytes(controls), mtime=0))
    index["fixed_sha256"] = file_digest(bundle)
    for i in range(len(ORDER)):
        raw = (paced / f"{i:02}.json.gz").read_bytes()
        record = decode_json(gzip.decompress(raw))
        same(read(paced / f"{i:02}.start.json"), record["spec"], "wrong start")
        audit(record, index["paced"], i)
        dest = out / f"{i:02}.json.gz"
        with dest.open("xb") as f:
            f.write(raw)
        index["trials"].append(file_digest(dest))
    write_json(out / "index.json", index)
    return file_digest(out / "index.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("fixed", "paced", "destination"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(retain(args.fixed, args.paced, args.destination))

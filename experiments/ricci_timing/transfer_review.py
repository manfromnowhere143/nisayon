"""Apply the fixed three-block decision. No solver needed for record review."""

import argparse
import json
from pathlib import Path

from nisayon.engine.contact_review import validate_bindings
from nisayon.engine.contact_rules import integer, pin, require, same
from nisayon.qualification.models import fields

from .audit import audit, monotone
from .pace_review import INDEX, detail
from .review import RECORDS, checked
from .transfer import ORDER, assignment, engine, sources


def decision(rows):
    same([r["method"] for r in rows], ORDER, "unbalanced panel")
    completed = {
        name: sum(r["outcome"] == "supported" for r in rows if r["method"] == name)
        for name in sorted(set(ORDER))
    }
    faster = []
    for start in (0, 3, 6):
        block = {r["method"]: r["latch_lag_ns"] for r in rows[start : start + 3]}
        faster.append(
            all(
                block["staged"][k] < block[other][k]
                for k in ("median", "p99")
                for other in ("select", "mach")
            )
        )
    return {
        "completed": completed,
        "lower_in_block": faster,
        "timing_criterion_met": all(faster) and sum(completed.values()) == 9,
    }


def review(directory, expected, *, replay=False):
    frame = fields(checked(directory / "index.json", pin(expected)), {"plan", "trials", "wall_ns"})
    plan = fields(frame["plan"], {"id", "sources", "native", "screen", "order", "scale", "seeds"})
    pin(plan["id"])
    same(
        [plan["order"], plan["screen"], plan["sources"]], [ORDER, INDEX, sources()], "study changed"
    )
    validate_bindings(plan["native"])
    seeds = [integer(x, 2**31, 2**32 - 1) for x in plan["seeds"]]
    require(len(set(seeds)) == len(seeds) == 3, "reset count")
    rows = []
    starts = {}
    for i, (name, item) in enumerate(zip(ORDER, frame["trials"], strict=True)):
        fields(item, {"sha256", "driver_cpu_ns"})
        monotone(item["driver_cpu_ns"])
        record = checked(directory / f"{i}.json.gz", item["sha256"])
        seed = seeds[i // 3]
        info = audit(record, plan, i, order=("ordinary",) * 9, assignment=assignment(seed))
        require(len(record["events"]) >= 2, "missing first packet")
        first = [record["trace"]["hashes"]["initial"], record["events"][1]["sensor"]]
        same(first, starts.setdefault(seed, first), "unmatched reset")
        if replay:
            execute = engine(seed, None)
            execute(record["spec"], replay=record)
        if i % 3 == 0:
            first_in_block = record
        row = detail(i, name, item, record, info, first_in_block)
        row["seed"] = seed
        rows.append(row)
    require(len({p[1] for p in starts.values()}) == 3, "repeated noise")
    monotone(sum(r["wall_ns"] for r in rows), frame["wall_ns"])
    return {**decision(rows), "trials": rows, "wall_ns": frame["wall_ns"], "native_replay": replay}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--sha256")
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    if (args.directory is None) != (args.sha256 is None):
        parser.error("provide both a directory and an independently held index digest")
    if args.directory is None:
        from .pins import TRANSFER

        args.directory, args.sha256 = RECORDS / "transfer", TRANSFER
    print(json.dumps(review(args.directory, args.sha256, replay=args.replay), indent=2))

"""Audit the paired timing methods and their complete task histories."""

import argparse
import json
from pathlib import Path

from nisayon.engine.contact_review import validate_bindings
from nisayon.engine.contact_rules import pin, same
from nisayon.qualification.models import fields

from .audit import audit, monotone
from .pace import ORDER, bindings
from .review import RECORDS, checked, distribution, metadata, reference

INDEX = "6151785020e020bb8e5820791678d5e82d021a454bd149bc231afafcc69a67a6"


def detail(i, name, item, record, report, baseline):
    trace = record["trace"]
    return {
        "trial": i,
        "method": name,
        "outcome": report["verdict"]["outcome"],
        "ticks": report["verdict"]["ticks"],
        "late": report["late"],
        "busy": report["busy"],
        "plant_overrun": report["plant_overrun"],
        "late_backup": report["late_backup"],
        "same_applied_commands": trace["hashes"]["actions"]
        == baseline["trace"]["hashes"]["actions"],
        "same_motion": trace["hashes"]["states"] == baseline["trace"]["hashes"]["states"],
        "driver_thread_ns": item["driver_cpu_ns"],
        "driver_process_ns": trace["cost"]["cpu_ns"],
        "worker_process_ns": record["worker_cpu"],
        "wall_ns": record["total_ns"],
        "latch_lag_ns": distribution(report["latch_lag_ns"]),
        **{
            k + "_ns": distribution(j[k] for j in report["jobs"])
            for k in ("dispatch", "validation", "availability")
        },
    }


def compare(folder: Path, expected: str, *, replay=False):
    frame = checked(folder / "index.json", pin(expected))
    fields(frame, {"plan", "trials", "wall_ns"})
    plan = fields(frame["plan"], {"id", "order", "native", "sources", "scale"})
    same(plan["order"], ORDER, "wait comparison order")
    pin(plan["id"])
    same(plan["sources"], bindings(), "wait comparison sources")
    validate_bindings(plan["native"])
    baseline = reference(metadata())["ordinary"]
    records = []
    for i, (name, item) in enumerate(zip(ORDER, frame["trials"], strict=True)):
        fields(item, {"sha256", "driver_cpu_ns"})
        monotone(item["driver_cpu_ns"])
        record = checked(folder / f"{i}.json.gz", item["sha256"])
        report = audit(record, plan, i, order=("ordinary",) * len(ORDER))
        if replay:
            from .run import execute

            execute(record["spec"], replay=record)
        records.append(detail(i, name, item, record, report, baseline))
    passes = [records[:3], records[3:][::-1]]
    eligible = [
        ORDER[i]
        for i in (1, 2)
        if all(
            block[i]["outcome"] == block[0]["outcome"] == "supported"
            and all(
                block[i]["latch_lag_ns"][k] < block[0]["latch_lag_ns"][k] for k in ("median", "p99")
            )
            for block in passes
        )
    ]
    monotone(sum(r["wall_ns"] for r in records), frame["wall_ns"])
    return {
        "trials": records,
        "lower_median_and_p99_with_completion": eligible,
        "wall_ns": frame["wall_ns"],
        "native_replay": replay,
        "deployment": "unresolved",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true")
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--sha256")
    args = parser.parse_args()
    if (args.directory is None) != (args.sha256 is None):
        parser.error("provide both a directory and an independently held index digest")
    print(
        json.dumps(
            compare(
                args.directory or RECORDS / "waits",
                args.sha256 if args.directory else INDEX,
                replay=args.replay,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

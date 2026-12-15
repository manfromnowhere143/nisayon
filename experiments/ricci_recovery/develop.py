"""Exposed histories from N123. The shadow arm pays for a rescue and ignores it."""

import argparse
import gzip
from pathlib import Path

from nisayon.engine.contact_rules import same
from nisayon.engine.io import canonical_bytes, digest

from ..ricci_deadline import check
from ..ricci_timing.loss import compare, history
from ..ricci_timing.review import checked
from .service import controlled

CASES = (10, 15, 6)
ORDER = "AXCBD"


def original(i):
    panel = checked(check.BASE / "confirmation/index.json", check.FRESH_INDEX)
    return checked(check.BASE / f"confirmation/{i:02}.json.gz", panel["trials"][i])["record"]


def treatment(reference, i, policy):
    return {**reference["spec"], "delay": [31] if i == 15 else [], "pressure": [], "policy": policy}


def block(i):
    reference = original(i)
    base = history(reference["events"])
    rows = []
    for policy in ORDER:
        spec = treatment(reference, i, policy)
        record, verdict, jobs = controlled(spec)
        h = history(record["events"])
        diff = compare(base, h)
        rescues = [j for j, (_, q) in enumerate(jobs) if q["route"] == "rescue"]
        if policy in "AX" or (policy in "BC" and not rescues):
            same(h, base, "unexpected change without rescue")
        elif policy in "BC":
            first = rescues[0]
            same(h[:first], base[:first], "different pre-intervention history")
            same(diff["issued"], first, "wrong first action")
            same(h[first][0], base[first][0], "different intervention input")
            same(h[first][2:], base[first][2:], "instantaneous application")
            if first + 1 < len(base):
                same(diff["applied"], first + 1, "wrong delayed application")
            for j in range(first):
                same(jobs[j][0], rows[0]["jobs"][j][0], "solver history changed")
            same(
                jobs[first][1]["first"],
                rows[0]["jobs"][first][1]["first"],
                "different primary solve",
            )
            for key in ("estimate", "before"):
                same(jobs[first][0][key], rows[0]["jobs"][first][0][key], "different state")
        if policy == "X":
            same([d for d, _ in jobs], [d for d, _ in rows[0]["jobs"]], "shadow changed state")
        row = {
            "spec": spec,
            "history": digest(h),
            "verdict": verdict,
            "changes": diff,
            "rescues": rescues,
            "jobs": jobs,
        }
        rows.append(row)
        print(
            i,
            policy,
            verdict["ticks"],
            verdict["outcome"],
            len(rescues),
            diff["issued"],
            flush=True,
        )
    return rows


def run():
    return [block(i) for i in CASES]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    args.out.mkdir(exist_ok=False)
    for i in CASES:
        data = block(i)
        with (args.out / f"{i}.json.gz").open("xb") as f:
            f.write(gzip.compress(canonical_bytes(data), mtime=0))

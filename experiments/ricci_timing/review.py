"""Audit retained measurements without a native environment. Optionally reproduce every signal."""

import argparse
import gzip
import json
from collections import Counter
from hashlib import sha256
from math import ceil
from pathlib import Path

from nisayon.engine.contact_review import validate_bindings
from nisayon.engine.contact_rules import assess, pin, require, same
from nisayon.engine.io import decode_json, digest
from nisayon.qualification.models import fields

from .audit import audit
from .contract import ASSIGNMENT, CASES, ORDER, PERIOD, sources

HERE = Path(__file__).parent
RECORDS = HERE / "evidence"
INDEX = "b186842d354180f9858d1fb28d3f9e4ab041de9bf4b9a77f808ff413b577cd80"
WAKE_PIN = "769b713fc26654fb8b4806d434643858c584bb29c95be43b3fe4d4e93fc0b381"
PRIOR = "4a3316e51af3203edd4683e44c9aa24d1f9cc4437106cc6ace4ca15a35bf5740"


def checked(path, expected):
    data = path.read_bytes()
    require(sha256(data).hexdigest() == expected, f"wrong digest for {path.name}")
    return decode_json(gzip.decompress(data) if path.suffix == ".gz" else data)


def metadata():
    index = checked(RECORDS / "index.json", INDEX)
    fields(index, {"fixed", "paced", "trials", "fixed_wall_ns", "paced_wall_ns", "fixed_sha256"})
    require(len(index["trials"]) == len(ORDER), "incomplete study")
    for kind in ["fixed", "paced"]:
        plan = index[kind]
        fields(plan, {"id", "mode", "clocks", "order", "sources", "native"})
        pin(plan["id"])
        validate_bindings(plan["native"])
        same(plan["sources"], sources(), "producer changed")
        same(
            [plan["mode"], plan["order"]],
            [kind, list(CASES) if kind == "fixed" else ORDER],
            "wrong enrollment",
        )
        require(plan["clocks"]["monotonic"]["monotonic"] is True, "missing clock")
    return index


def measured(index, i):
    return checked(RECORDS / f"{i:02}.json.gz", index["trials"][i])


def reference(index):
    prior = checked(HERE.parent / "ricci_research/evidence/occupancy.json.gz", PRIOR)
    fixed = checked(RECORDS / "fixed.json.gz", index["fixed_sha256"])
    fields(fixed, set(CASES))
    for name, (side, slots) in CASES.items():
        r = fixed[name]
        verdict = assess(r["trace"], {**ASSIGNMENT, "case": name})
        same(verdict, r["verdict"], "incorrect fixed verdict")
        require(len(r["states"]) == verdict["ticks"], "fixed state count")
        for state in r["states"]:
            pin(state)
        same(digest(r["states"][:650]), r["motion"], "state summary")
        if side != "after":
            matches = [s["motion_sha256"] for s in prior["rows"] if s["reserved"] == list(slots)]
            same(matches, [r["motion"]], "original comparison diverged")
    return fixed


def distribution(values):
    xs = sorted(values)
    if not xs:
        return None
    return {
        label: xs[ceil(len(xs) * q / 100) - 1]
        for label, q in (("median", 50), ("p99", 99), ("max", 100))
    }


def pair(b, c):
    """Only interpret the two stalls together if the first changed command has a common past."""
    left, right = b["events"], c["events"]
    if min(len(left), len(right)) <= 225:
        return {"matched": False}
    for i in range(226):
        keys = ("sensor", "physics", "applied", "drive") + (("issued",) if i < 225 else ())
        if any(left[i][key] != right[i][key] for key in keys):
            return {"matched": False}
    before, after = left[225]["job"], right[225]["job"]
    if (
        not before
        or not after
        or any(
            before["reply"][key] != after["reply"][key] for key in ("torque", "accept", "release")
        )
    ):
        return {"matched": False}
    first = {
        k: next(
            (i for i, (x, y) in enumerate(zip(left, right, strict=False)) if x[k] != y[k]), None
        )
        for k in ("issued", "applied", "drive", "physics", "sensor")
    }
    return {"matched": True, "first_difference": first}


def review(*, replay=False):
    index = metadata()
    fixed = reference(index)
    records = []
    comparisons = []
    paired = {}
    for i, case in enumerate(ORDER):
        raw = measured(index, i)
        report = audit(raw, index["paced"], i)
        records.append(report)
        original = fixed[case]
        report["same_task_motion"] = original["motion"] == report["motion"]
        report["same_full_motion"] = (
            original["trace"]["hashes"]["states"] == raw["trace"]["hashes"]["states"]
        )
        report["fixed_outcome"] = original["verdict"]["outcome"]
        if case in ("B", "C"):
            paired[case] = raw
            if len(paired) == 2:
                comparisons.append(pair(paired["B"], paired["C"]))
                paired.clear()
        if replay:
            from .run import execute

            execute(raw["spec"], replay=raw)
    jobs = [j for r in records for j in r["jobs"]]
    ordinary = [j for j in jobs if j["hold"] == "none"]
    summary = {
        "outcomes": dict(Counter(r["verdict"]["outcome"] for r in records)),
        "fixed_outcome_changes": [
            r["trial"] for r in records if r["fixed_outcome"] != r["verdict"]["outcome"]
        ],
        "same_full_motion": sum(r["same_full_motion"] for r in records),
        "intervals": sum(r["verdict"]["ticks"] for r in records),
        "started": len(jobs),
        "unheld": len(ordinary),
        "held_before": sum(j["hold"] == "before" for j in jobs),
        "held_after": sum(j["hold"] == "after" for j in jobs),
        "unheld_late": sum(j["validation"] > PERIOD for j in ordinary),
        "timely_but_unavailable": sum(j["validation"] <= PERIOD < j["availability"] for j in jobs),
        "unheld_timely_but_unavailable": sum(
            j["validation"] <= PERIOD < j["availability"] for j in ordinary
        ),
        "unheld_ns": {
            k: distribution(j[k] for j in ordinary)
            for k in ("policy", "thread_cpu", "dispatch", "validation", "ack", "availability")
        },
        "latch_lag_ns": distribution(t for r in records for t in r["latch_lag_ns"]),
        "unavailable": sum(len(r["busy"]) for r in records),
        "backup_overruns": sum(len(r["late_backup"]) for r in records),
        "plant_overruns": sum(len(r["plant_overrun"]) for r in records),
        "before_after": comparisons,
        "timing_reproduced": False,
        "native_replay": replay,
        "fixed_wall_ns": index["fixed_wall_ns"],
        "paced_wall_ns": index["paced_wall_ns"],
        "scope": "This local software path and exposed simulation. Hardware qualification unresolved.",
    }
    return summary, records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true")
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    summary, records = review(replay=args.replay)
    if args.full:
        summary["trials"] = records
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

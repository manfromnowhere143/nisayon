"""Recheck the G1 actuation histories from records alone."""

import argparse
import gzip
import io
import json
import sys
import zlib
from collections import Counter
from pathlib import Path

from examples.qualification.actuator_receipt.plan import SCHEMA as PARENT_SCHEMA
from examples.qualification.command_delivery.audit import check_sources
from nisayon.engine.contact_rules import integer, pin, require, same
from nisayon.engine.io import canonical_bytes, decode_json, digest
from nisayon.qualification.bundle import MAX_FILE_BYTES, MAX_PAYLOAD_BYTES, _read_bundle
from nisayon.qualification.models import fields

from . import audit, plan

FOLDER = Path(__file__).resolve().parents[3] / "docs/experiments/results/g1-latch-2026-12-14"
PINS = {
    "recovery": "d3f56b2668ccb1b06b26b7673476b30fae48eab5fb696397d7b916fd4130689d",
    "retry": "5ab82a2924b268886f281b239b2e1dccd6fb4380d7d185b0508e6bc78871af21",
    "neighbors": "9304d137cb1b51ba3db7e6b3f1956995ee5d85e4bb2f6250f43afec070a216f7",
    "resolution": "6cdd551a524a87b8ec87c32119f00a5bfaedf54749ae443b64e5678197c4389b",
}
RESOLUTION = "6213790e618fd2eb18778aa7b52af2a9beadf18564928754e6a1f86750c9a026"
CHALLENGE = "c6d3c7b6908c2bfc971601e5191032e82497a756cdfc5c2f563fc5242bcb0375"
SOURCES = {
    "assignment": "3c7b69894bc606723be9aa3fea59d3746ac4365dccdc9205c7a7dd0bf7487106",
    "driver": "c59814b8e67e9d53037ae00145ec6c209d6d0705f3f3dcbad5dedb4099a42d2f",
    "service": "ac1d1dac6510bbc6bd768af2e8d592a3931fefd06319ef3a92bf6c7770c11286",
    "worker": "42a92ba07a0033dc5c899cda2fef6a54b842f1df4f731db54761810dafb629b4",
}


def _expand(member):
    with gzip.GzipFile(fileobj=io.BytesIO(member)) as stream:
        data = stream.read(MAX_FILE_BYTES + 1)
    require(len(data) <= MAX_FILE_BYTES, "oversized trial")
    return data


def parent_record(spec):
    control = spec["parent"]
    path = plan.FOLDER / (control["phase"] + ".nisayon.zip")
    _, payload, actual = _read_bundle(path, schema=PARENT_SCHEMA)
    same(actual, control["sha256"], "wrong parent control")
    name = f"evidence/{control['index']:02}.result.json.gz"
    return decode_json(_expand(payload[name]))


def derive(payload):
    remaining = dict(payload)
    expanded = 0

    def take(name):
        nonlocal expanded
        raw = remaining.pop(
            "evidence/" + name + ".json" + (".gz" if name.endswith(".result") else "")
        )
        if name.endswith(".result"):
            raw = _expand(raw)
        expanded += len(raw)
        require(expanded <= MAX_PAYLOAD_BYTES, "oversized frame")
        return decode_json(raw)

    spec = take("plan")
    neighbors = spec["case"] == "neighbors"
    refined = spec["case"] == "resolution"
    if refined or neighbors:
        extra = {"resolution": RESOLUTION} if refined else {"challenge": CHALLENGE}
        check_sources(spec["bindings"], **SOURCES, **extra)
        base, frame = plan.manifest("retry", spec["bindings"], spec["run_id"])
        slots = base["assignments"]
        if refined:
            assignments = [
                dict(slots[i], subdivisions=n) for n in audit.FACTORS for i in (0, *audit.SELECTED)
            ]
        else:
            assignments = [
                dict(slots[i], interval=k) for k in (333, 332, 334) for i in audit.SELECTED
            ]
        expected = dict(base, case=spec["case"], assignments=assignments)
    else:
        check_sources(spec["bindings"], **SOURCES)
        expected, frame = plan.manifest(spec["case"], spec["bindings"], spec["run_id"])
    same(spec, expected, "changed enrollment")
    parent = parent_record(spec)
    trials = []
    for i in range(len(spec["assignments"])):
        request = take(f"{i:02}.start")
        same(request, plan.request(spec, i), "wrong assignment or order")
        trials.append(audit.verify(request, take(f"{i:02}.result"), frame, parent))
    cost = fields(take("cost"), {"elapsed_ns"})
    elapsed = integer(cost["elapsed_ns"], 1, 10**15)
    require(sum(t["cost"]["total_ns"] for t in trials) <= elapsed, "overlapping charges")
    require(not remaining, "extra evidence")
    return {
        "plan": spec,
        "elapsed_ns": elapsed,
        "trials": trials,
        **(
            audit.compare_resolutions(trials)
            if refined
            else audit.compare(trials, intact=not neighbors)
        ),
        "confirmation": "not_opened",
    }


def read(path, expected):
    index, payload, actual = _read_bundle(Path(path), schema=plan.SCHEMA)
    same(actual, pin(expected), "wrong external checkpoint")
    saved = payload.pop("assessment.json")
    report = derive(payload)
    same(index["plan_sha256"], digest(report["plan"]), "different plan")
    require(saved == canonical_bytes(report), "saved assessment contradicts records")
    return report


def summary(report):
    trials, pairs = report["trials"], report["pairs"]
    slots = report["plan"]["assignments"]
    extra = {}
    if report["plan"]["case"] == "resolution":
        extra["outcomes_by_local_step_ns"] = {
            plan.STEP // n: [
                t["task"]["outcome"]
                for slot, t in zip(slots, trials, strict=True)
                if slot["subdivisions"] == n
            ]
            for n in audit.FACTORS
        }
    return {
        **extra,
        "case": report["plan"]["case"],
        "tasks": dict(Counter(t["task"]["outcome"] for t in trials)),
        "steps": sum(t["application"]["steps"] for t in trials),
        "violations_by_trial": {
            str(i): t["task"]["violations"] for i, t in enumerate(trials) if t["task"]["violations"]
        },
        "equal_moment_pairs": len(pairs),
        "different_next_states": sum(not p["same_next_state"] for p in pairs),
        "different_outcomes": [
            {
                "trials": p["indices"],
                "interval": slots[p["indices"][0]]["interval"],
                "step_ns": trials[p["indices"][0]]["application"].get("fine_step_ns", plan.STEP),
                "losses": p["losses"],
                "outcomes": p["outcomes"],
            }
            for p in pairs
            if len(set(p["outcomes"])) > 1
        ],
        "separating_steps_across_these_pairs": report["single_step_for_all_masks"],
        "confirmation": report["confirmation"],
    }


def repeat_differences(original, installed):
    """Compare physical records separately from host scheduling and acquisition cost."""
    keys = ("application", "task", "hashes", "state_after_interval", "end", "skips")
    changes = {}
    timing = {}

    def retry_fields(trial, clock):
        return [
            {k: v for k, v in row.items() if k.endswith("_ns") == clock} for row in trial["retries"]
        ]

    for j, i in enumerate(audit.SELECTED):
        same(
            original["plan"]["assignments"][i],
            installed["plan"]["assignments"][j],
            "different repeat",
        )
        x, y = original["trials"][i], installed["trials"][j]
        changed = [key for key in keys if canonical_bytes(x[key]) != canonical_bytes(y[key])]
        if canonical_bytes(retry_fields(x, False)) != canonical_bytes(retry_fields(y, False)):
            changed.append("retry_decisions")
        if changed:
            changes[str(i)] = changed
        if retry_fields(x, True) != retry_fields(y, True):
            timing[str(i)] = [retry_fields(x, True), retry_fields(y, True)]
    return {"physical_or_decision": changes, "retry_clocks_ns": timing}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--archive", type=Path)
    group.add_argument("--export", type=Path, nargs=2, metavar=("FOLDER", "OUTPUT"))
    parser.add_argument("--sha256")
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    if (args.archive is None) != (args.sha256 is None) or (args.export and args.full):
        parser.error("use --archive with --sha256, or --export FOLDER OUTPUT")
    try:
        if args.export:
            from examples.qualification.actuator_receipt.export import export_checked

            result = export_checked(*args.export, schema=plan.SCHEMA, derive=derive, read=read)
        else:
            if args.archive:
                records = [read(args.archive, args.sha256)]
            else:
                records = [read(FOLDER / (case + ".nisayon.zip"), PINS[case]) for case in PINS]
                same([r["plan"]["case"] for r in records], list(PINS), "different cases")
            result = records if args.full else [summary(r) for r in records]
            if not args.archive and not args.full:
                result[2]["repeat_differences"] = repeat_differences(records[1], records[2])
        print(json.dumps(result, allow_nan=False, indent=2))
    except (
        ValueError,
        TypeError,
        IndexError,
        KeyError,
        OverflowError,
        EOFError,
        gzip.BadGzipFile,
        zlib.error,
    ) as exc:
        print("Invalid actuation evidence", exc, file=sys.stderr)
        return 1
    except OSError as exc:
        print("Cannot transfer evidence", exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Source-bound enrollment and the finite diagnostic comparison."""

import argparse
import gzip
import secrets
from collections import Counter
from pathlib import Path
from time import monotonic_ns as clock

from nisayon.engine.contact_review import validate_bindings
from nisayon.engine.contact_rules import assess, pin, require, same
from nisayon.engine.io import canonical_bytes, digest, file_digest, write_json

from ..ricci_state import pins, study
from ..ricci_timing.review import checked
from ..ricci_timing.transfer import assignment
from .diagnose import UNKNOWN

HERE = Path(__file__).parent
SINGLE = ("sham", "driver", "dispatch", "wait", "cpu", "delivery")
LABELS = (*SINGLE, "mixed")
WINDOWS = (tuple(range(238, 315, 11)), tuple(range(652, 729, 11)))
ORDER = (False, True, True, False)


def sources():
    return (
        study.sources()
        | {"state/" + name: file_digest(study.HERE / name) for name in ("report.py", "pins.py")}
        | {
            "deadline/" + name: file_digest(HERE / name)
            for name in ("PLAN.md", "study.py", "diagnose.py", "runtime.py", "review.py")
        }
    )


def validate(plan):
    pin(plan["id"])
    validate_bindings(plan["native"])
    same(plan["sources"], sources(), "source changed")
    for schedules in plan["schedules"]:
        for schedule, window in zip(schedules, WINDOWS, strict=True):
            same([t for t, _ in schedule], list(window), "changed onset")
            same(sorted(label for _, label in schedule), sorted(LABELS), "invalid block")
    require(len(plan["schedules"]) == 2, "wrong number of resets")


def treatment(plan, i):
    block = i // 2
    old = checked(study.HERE / "evidence/panel/index.json", pins.PANEL)["plan"]
    spec = assignment(old["seeds"][block])
    return {
        **spec,
        "arm": "A",
        "holds": [],
        "case": "ordinary",
        "recipe": {**spec["recipe"], "mu_milli": (600, 650)[block]},
        "trial": i,
        "plan": digest(plan),
        "schedule": sum(plan["schedules"][block], []),
        "trace": ORDER[i],
    }


def decision(rows):
    same(sorted(row["label"] for row in rows), sorted(LABELS * 8), "incomplete probe panel")
    tables = {}
    for method in ("elapsed", "diagnosis"):
        tables[method] = {
            label: dict(Counter(r[method] for r in rows if r["label"] == label)) for label in LABELS
        }
    scores = {k: sum(v[label].get(label, 0) for label in SINGLE) for k, v in tables.items()}
    correct = tables["diagnosis"]
    gates = {
        "coverage": all(correct[k].get(k, 0) >= 6 for k in SINGLE),
        "no_false_location": all(
            r["diagnosis"] in (r["label"], UNKNOWN, "missing", "sham") for r in rows
        ),
        "mixed": correct["mixed"].get(UNKNOWN, 0) >= 6
        and all(r["diagnosis"] == UNKNOWN for r in rows if r["label"] == "mixed" and r["exposed"]),
        "erasure": any(r["erased"] is not None for r in rows)
        and all(r["erased"] == UNKNOWN for r in rows if r["erased"] is not None),
        "both_windows": all(
            any(r["trace"] == flag and r["window"] == w and r["exposed"] for r in rows)
            for flag in ORDER[:2]
            for w in range(2)
        ),
        "improvement": scores["diagnosis"] > scores["elapsed"],
    }
    return {"confusion": tables, "correct": scores, "criteria": gates, "pass": all(gates.values())}


def acquire(out, plan, treatments, run, bindings):
    out.mkdir(parents=True, exist_ok=False)
    start = clock()
    write_json(out / "plan.json", plan)
    entries = []
    for i, spec in enumerate(treatments):
        write_json(out / f"{i:02}.start.json", spec)
        try:
            packet = run(spec)
            path = out / f"{i:02}.json.gz"
            with path.open("xb") as stream:
                stream.write(gzip.compress(canonical_bytes(packet), compresslevel=6, mtime=0))
            same(plan["sources"], bindings(), "source changed during acquisition")
            score = assess(packet["record"]["trace"], spec)
            entries.append(file_digest(path))
            print(i, score["ticks"], score["outcome"], flush=True)
        except BaseException as exc:
            write_json(
                out / f"{i:02}.failure.json", {"type": type(exc).__name__, "ns": clock() - start}
            )
            raise
    index = out / "index.json"
    write_json(index, {"plan": plan, "trials": entries, "elapsed_ns": clock() - start})
    print(file_digest(index), flush=True)


def collect(out):
    from examples.qualification.contact_transition import native

    from .runtime import live

    rng = secrets.SystemRandom()
    plan = {
        "id": secrets.token_hex(32),
        "sources": sources(),
        "native": native.bindings(),
        "schedules": [
            [
                [[tick, label] for tick, label in zip(w, rng.sample(LABELS, len(w)), strict=True)]
                for w in WINDOWS
            ]
            for _ in range(2)
        ],
    }
    validate(plan)
    acquire(out, plan, [treatment(plan, i) for i in range(len(ORDER))], live, sources)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    collect(parser.parse_args().directory)

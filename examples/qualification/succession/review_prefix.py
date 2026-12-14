"""Check all timed archives against the exposed fixed study without a simulator."""

from __future__ import annotations

import argparse
import itertools
import json
import sys
import tarfile
import tempfile
from pathlib import Path
from statistics import median

import reference
from reference import check
from review import DEFAULT, PIN, _campaign, read

from nisayon.engine.io import canonical_bytes, digest, file_digest
from nisayon.engine.succession_review import RULE

PACKET = DEFAULT.parents[1] / "verified-prefix-2026-12-14" / "study"
INDEX = "edb63e1f9eb3169064784ab9cecdc7ca0f395d650f926bc9ad5e4fc367b1c8e9"
MODES = ("full", "call", "session")


def timing(row, attempts):
    cost = row["cost"]
    stages = cost["stages"]
    check(len(stages) == 7, "missing stage timing")
    inclusive = cost["inclusive"]["wall_ns"]
    check(0 < inclusive <= row["outer"]["wall_ns"], "impossible wall time")
    return {
        "setup_s": row["setup"]["wall_ns"] / 1e9,
        "create_s": cost["create"]["wall_ns"] / 1e9,
        "enroll_s": sum(s["enroll"]["wall_ns"] for s in stages) / 1e9,
        "run_s": sum(s["run"]["wall_ns"] for s in stages) / 1e9,
        "reset_s": sum(a["cost"]["reset_ns"] for a in attempts) / 1e9,
        "export_s": cost["export"]["wall_ns"] / 1e9,
        "review_s": cost["review"]["wall_ns"] / 1e9,
        "wall_s": inclusive / 1e9,
        "cpu_s": (cost["inclusive"]["cpu_ns"] + cost["inclusive"]["child_cpu_ns"]) / 1e9,
        "outer_s": row["outer"]["wall_ns"] / 1e9,
        "peak_mib": row["max_rss_bytes"] / 2**20,
    }


def review(folder, pin):
    index = read(folder / "index.json", pin)
    plan = read(folder / "plan.json", index["plan"])
    base = read(DEFAULT / "index.json", PIN)
    freeze = read(DEFAULT / "freeze.json", base["freeze"])
    fixed = read(DEFAULT / "fixed.json", base["arms"]["fixed"])
    spec = freeze["spec"]
    check(plan["study"] == PIN and plan["old_driver"] == freeze["files"]["run.py"], "lineage")
    check(reference.sha(spec["rules"]) == digest(RULE), "different rule")
    check(file_digest(Path(reference.__file__)) == freeze["files"]["reference.py"], "scorer")
    bindings = freeze["bindings"]
    bindings["source"]["orchestrator"] = plan["writer"]
    orders = [list(p) for p in itertools.permutations(MODES)]
    check(plan["orders"] == orders, "missing permutation")
    schedule = [(i, mode) for i, modes in enumerate(orders) for mode in modes]
    check(len({r["campaign"] for r in index["runs"]}) == len(schedule), "repeated history")
    path = folder / "archives.tar.xz"
    check(file_digest(path) == index["archives"], "transport digest")
    samples = {mode: [] for mode in MODES}
    calls = {"full": 882, "call": 693, "session": 315}
    with tempfile.TemporaryDirectory() as tmp, tarfile.open(path, "r|xz") as tar:
        for (i, mode), row, member in zip(schedule, index["runs"], tar, strict=True):
            check((row["block"], row["mode"]) == (i, mode), "wrong order")
            check(member.name == row["name"] == f"{i}-{mode}.nisayon.zip", "wrong member")
            check(member.isfile() and 0 < member.size == row["bytes"] <= 8 << 20, "member size")
            # Never use a member name as a destination.
            with tar.extractfile(member) as source:
                (Path(tmp) / "fixed.nisayon.zip").write_bytes(source.read())
            votes, attempts = _campaign(Path(tmp), "fixed", row, spec, bindings)
            check(canonical_bytes(votes) == canonical_bytes(fixed["decisions"]), "fixed readings")
            check(len(attempts) == 63 and all(a["cost"] for a in attempts), "missing attempt")
            check(
                row["calls"] == {"_metrics": calls[mode], "_receipts": 22, "execute": 63},
                "unexpected recorded counts",
            )
            samples[mode].append(timing(row, attempts))

    medians = {
        mode: {k: median(s[k] for s in rows) for k in rows[0]} for mode, rows in samples.items()
    }
    wall = {mode: [s["wall_s"] for s in rows] for mode, rows in samples.items()}
    ratios = {
        mode: [x / y for x, y in zip(wall[mode], wall["session"], strict=True)]
        for mode in ("full", "call")
    }
    reduction = 1 - median(wall["session"]) / median(wall["full"])
    missing = sum(t["metrics"] is None for d in fixed["decisions"] for t in d["readings"])
    check(missing == 1, "unexpected missingness")
    return {
        "index": pin,
        "archives": len(schedule),
        "attempts": 63 * len(schedule),
        "missing": missing * len(schedule),
        "verdicts_per_archive": [d["status"] for d in fixed["decisions"]],
        "metric_checks_per_archive": calls,
        "median": medians,
        "wall_s": wall,
        "paired_ratio_to_session": ratios,
        "fraction_saved_vs_full": reduction,
        "timing_criterion_met": min(ratios["full"]) > 1 and reduction >= 0.25,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, default=PACKET)
    parser.add_argument("--sha256", default=INDEX)
    args = parser.parse_args()
    result = review(args.folder, args.sha256)
    check(
        not {
            "mujoco",
            "nisayon.engine.slider_native",
            "nisayon.engine.succession",
            "run",
            "comparison",
        }.intersection(sys.modules),
        "unexpected producer import",
    )
    print(json.dumps(result, indent=2))

"""Recompute the five pinned Lift studies and compare an ordinary monitor."""

import argparse
import itertools
import json
import time
from pathlib import Path

from nisayon.engine import lift_regions
from nisayon.engine.io import decode_json
from nisayon.engine.lift_regions import _measure, _require
from nisayon.qualification.bundle import _read_bundle

from . import delay, exclusion, ordinary, review_transfer, triple

PINS = {
    "lift": (
        lift_regions.SCHEMA,
        "f1d7a990a04b66c30b694dc5cec80ab6b0adc093cce707cc2a989246208f3770",
    ),
    "transfer": (review_transfer.SCHEMA, exclusion.TRANSFER),
    "exclusion": (exclusion.SCHEMA, delay.EXCLUDED),
    "delay": (delay.SCHEMA, triple.DELAY),
    "triple": (triple.SCHEMA, "059991e57700616baca6aa34111fdc5e3bde994fb815e0172d03b7e748197c3c"),
}


def _all(folder):
    for name, (schema, pin) in PINS.items():
        path = folder / f"{name}.nisayon.zip"
        _, files, sha = _read_bundle(path, schema=schema, identity_field="protocol_sha256")
        _require(sha == pin, "different archive")
        members = []
        for key, payload in files.items():
            if key.startswith("evidence/") and key.endswith(".json"):
                r = decode_json(payload)
                if isinstance(r, dict) and "rows" in r:
                    members.append(r)
        yield name, members


def compare(records, primary, zero, relaxed, conflict):
    """Cross-check arithmetic given the same authenticated-by-pin inputs."""
    for group in records.values():
        for row in group:
            a, b, done, n, updates = ordinary.trace(row)
            region, m = _measure(row)
            if region:
                _require(
                    (a, b) == (ordinary._key(region.first), ordinary._key(region.last) + 1),
                    "different interval",
                )
            _require(
                (done, n, updates) == (m["completed"], m["calls"], m["updates"]),
                "different outcome",
            )
    best = primary["choice"]
    _require(
        ordinary.primary(records["lift"])
        == (
            primary["common_regions"],
            primary["eligible_regions"],
            (best["updates"], best["calls"], best["first"]),
        ),
        "different common regions or optimum",
    )
    retained = records["transfer"] + records["exclusion"]
    bad, gaps, size = ordinary.exclusion(retained)
    _require(
        bad == {k: (r["first"], r["last"]) for k, r in zero["violations"].items()}
        and not gaps
        and size == len(zero["certificate"]["chosen"]),
        "different exclusion",
    )

    def on_triple(group):
        return [r for r in group if r["seed"] in triple.SEEDS]

    violations, gaps, length = ordinary.exclusion(
        on_triple(retained), on_triple(records["delay"]), allow_delay=True
    )
    _require(
        not gaps
        and length == len(conflict["cover"]["chosen"])
        and relaxed["status"] == "infeasible",
        "different conflict",
    )
    base = {r["seed"]: ordinary.trace(r) for r in records["transfer"] if r["mode"] == "always"}
    matrix = {(r["seed"], r["threshold"]): ordinary.trace(r) for r in records["triple"]}
    pairs = []
    for pair in itertools.combinations(triple.SEEDS, 2):
        valid = [
            t
            for t in triple.TESTS
            if all(ordinary._admissible(matrix[s, t], base[s]) for s in pair)
            and sum(matrix[s, t][4] for s in pair) < sum(base[s][4] for s in pair)
        ]
        pairs.append({"pair": list(pair), "witnesses": valid})
    _require(pairs == conflict["pairs"], "pairwise decisions differ")
    return {
        "episodes": sum(map(len, records.values())),
        "zero_delay_minimum": size,
        "triple_minimum": length,
        "triple_violations": len(violations),
        "all_checked_results_agree": True,
    }


def review(folder):
    start = time.perf_counter_ns()
    primary = lift_regions.review(folder / "lift.nisayon.zip", expected_sha256=PINS["lift"][1])
    path = folder / "transfer.nisayon.zip"
    panel = review_transfer.review(path, exclusion.TRANSFER)
    zero = exclusion.review(folder / "exclusion.nisayon.zip", delay.EXCLUDED, path)
    relaxed = delay.review(folder / "delay.nisayon.zip", triple.DELAY, folder)
    conflict = triple.review(folder / "triple.nisayon.zip", PINS["triple"][1], folder)
    _require(
        len({r["context"] for r in (primary, panel, zero, relaxed, conflict)}) == 1,
        "different experiments",
    )
    read_ns = time.perf_counter_ns() - start
    monitor = compare(dict(_all(folder)), primary, zero, relaxed, conflict)
    return {
        "seeds": conflict["seeds"],
        "always": conflict["baseline"],
        "direct": conflict["direct"],
        "pairs": conflict["pairs"],
        "each_pair_separately": conflict["all_pairs_pass_separately"],
        "joint_without_delay_limit": relaxed["status"],
        "original_family": zero["fixed_family"],
        "selected": primary["choice"],
        "panel": panel["summary"],
        "ordinary": monitor,
        "review_ns_including_nested_rechecks": read_ns,
        "additional_comparison_ns_including_readback": time.perf_counter_ns() - start - read_ns,
        "scope": "Deterministic simulation on exposed resets. No deployment decision.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=review_transfer.RESULT)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = review(args.folder)
    if args.json:
        print(json.dumps(result, indent=2))
        return
    print(result["scope"])
    print("       threshold        ", *result["seeds"], "  (calls/updates, X = missed lift)")
    for row in [{"threshold": "always", "results": result["always"]}, *result["direct"]]:
        cells = [
            f"{m['calls']}/{m['updates']}" if m["completed"] else f"X/{m['updates']}"
            for m in row["results"]
        ]
        print(f"{row['threshold']!s:>22}   ", "  ".join(f"{c:>5}" for c in cells))
    print("Each pair separately has a witness:", result["each_pair_separately"])
    print("One threshold for all three, even allowing delay:", result["joint_without_delay_limit"])
    print("Ordinary calculation agreed on", result["ordinary"]["episodes"], "episodes.")


if __name__ == "__main__":
    main()

"""Recheck all pairs on exposed resets, keeping the original evidence immutable."""

from __future__ import annotations

import argparse
import copy
import gzip
import json
import math
import sys
import time
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path

import reference
from reference import check
from review import DEFAULT, PIN, read, review

from nisayon.engine.io import canonical_bytes, decode_json, file_digest, write_json
from nisayon.engine.succession_review import _metrics, obligations


def inputs():
    index = read(DEFAULT / "index.json", PIN)
    freeze = read(DEFAULT / "freeze.json", index["freeze"])
    spec = freeze["spec"]
    velocities = sorted({50, *(v for a in ("fixed", "live") for p in spec[a] for v in p)})
    configs = [spec["baseline"], *(s["candidate"] for s in spec["stages"])]
    check(len(velocities) == 29 and len(configs) == 6, "unexpected frame")
    return freeze, [(v, c) for v, c in product(velocities, configs)]


def capture(folder):
    start, cpu = time.perf_counter_ns(), time.process_time_ns()
    from nisayon.engine import slider_native

    folder.mkdir(parents=True, exist_ok=False)
    freeze, assignments = inputs()
    check(slider_native.bindings() == freeze["bindings"], "environment or producer mismatch")
    write_json(
        folder / "plan.json",
        {"study": PIN, "assignments": assignments, "driver": file_digest(Path(__file__))},
    )
    with (
        (folder / "trials.json.gz").open("xb") as raw,
        gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, compresslevel=5) as out,
    ):
        for v, c in assignments:
            begin, proc = time.perf_counter_ns(), time.process_time_ns()
            trace, reset = slider_native.execute(c, v)
            cost = {
                "wall_ns": time.perf_counter_ns() - begin,
                "cpu_ns": time.process_time_ns() - proc,
                "reset_ns": reset,
            }
            out.write(
                canonical_bytes({"mm_s": v, "config": c, "trace": trace, "cost": cost}) + b"\n"
            )
            check(
                _metrics(trace, c, v, freeze["bindings"]["reset"]) is not None, "missing endpoint"
            )
    check(slider_native.bindings() == freeze["bindings"], "runtime changed")
    index = {name: file_digest(folder / name) for name in ("plan.json", "trials.json.gz")}
    index.update(wall_ns=time.perf_counter_ns() - start, cpu_ns=time.process_time_ns() - cpu)
    write_json(folder / "index.json", index)
    print(file_digest(folder / "index.json"))


def reread(folder, pin):
    review(DEFAULT, PIN)
    freeze, assignments = inputs()
    index = read(folder / "index.json", pin)
    plan = read(folder / "plan.json", index["plan.json"])
    check(
        canonical_bytes(plan)
        == canonical_bytes(
            {"study": PIN, "assignments": assignments, "driver": file_digest(Path(__file__))}
        ),
        "plan",
    )
    archive = folder / "trials.json.gz"
    check(file_digest(archive) == index["trials.json.gz"], "changed panel")
    observations = {}
    reset = 0
    with gzip.open(archive) as stream:
        for (v, c), line in zip(assignments, stream, strict=True):
            row = decode_json(line)
            check((row["mm_s"], row["config"]) == (v, c), "assignment")
            reset += row["cost"]["reset_ns"]
            trace = row["trace"]
            m = _metrics(trace, c, v, freeze["bindings"]["reset"])
            check(
                m is not None and reference.observe(trace, c, v, freeze["bindings"]["reset"]) == m,
                "primitive disagreement",
            )
            observations.setdefault(v, {})[reference.sha(c)] = (trace, m)
    checked = 0
    old_index = read(DEFAULT / "index.json", PIN)
    spec = freeze["spec"]
    for arm, p in old_index["arms"].items():
        decisions = read(DEFAULT / (arm + ".json"), p)["decisions"]
        for i, d in enumerate(decisions):
            roles = reference.fixed_configs(spec, i)
            for item in d["readings"]:
                trace, _ = observations[item["velocity"]][reference.sha(roles[item["role"]])]
                if item["metrics"] is None:
                    trace = copy.deepcopy(trace)
                    trace["rows"][-1][0] = None
                check(reference.sha(trace) == item["trajectory"], "inconsistent repeat")
                checked += 1
    check(checked == 315, "coverage")
    return spec, observations, reset


def paired_count(passing):
    rest = sorted(set(passing) - {50})
    count = sum(all(passing[v] for v in (50, a, b)) for a, b in combinations(rest, 2))
    expected = math.comb(sum(passing[v] for v in rest), 2) if passing[50] else 0
    check(count == expected, "pair enumeration")
    return count


def assess(spec, observations, i):
    roles = reference.fixed_configs(spec, i)
    passed, shifted, gains, failures = {}, {}, {}, {}
    for v, data in observations.items():
        root, parent, candidate = (
            data[reference.sha(roles[r])][1] for r in ("root", "parent", "candidate")
        )
        problems = obligations({v: [root, parent, candidate]}, restoration=False)
        check(all(r == "candidate" for _, r, _ in problems), "lost baseline or parent")
        gains[v] = (parent["error_m"] - candidate["error_m"]) * 1000
        failures[v] = [name for _, _, name in problems]
        passed[v] = not problems
        shifted[v] = not (set(failures[v]) - {"root_peak"}) and (
            Fraction(candidate["peak_m_s"]) - Fraction(parent["peak_m_s"]) <= Fraction(7, 50)
        )
    return {
        "proposal": i,
        "passing_velocities": sum(passed.values()),
        "passing_panels": paired_count(passed),
        "moving_limit_panels": paired_count(shifted),
        "range_mm": [min(gains.values()), max(gains.values())],
        "gains_by_mm_s": gains,
        "failures_by_mm_s": {v: p for v, p in failures.items() if p},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--capture", action="store_true")
    mode.add_argument("--review", metavar="EXPECTED_INDEX_SHA256")
    args = parser.parse_args()
    if args.capture:
        capture(args.folder)
        return
    spec, observations, reset = reread(args.folder, args.review)
    findings = [assess(spec, observations, i) for i in range(1, 6)]
    check(
        not {"mujoco", "nisayon.engine.slider_native", "nisayon.engine.succession"}.intersection(
            sys.modules
        ),
        "producer import",
    )
    print(
        json.dumps(
            {
                "study": PIN,
                "index": args.review,
                "assigned": sum(map(len, observations.values())),
                "reset_ns": reset,
                "panels_per_proposal": math.comb(len(observations) - 1, 2),
                "proposals": findings,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

"""Recheck every retained solution, assignment and denominator before summary."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from experiments.ricci_brain02.evidence import sha256, write_json

from .quality import Problem, assess


def local_member(root, name):
    relative = Path(name)
    if relative.is_absolute() or ".." in relative.parts or str(relative) != name:
        raise ValueError("unsafe member")
    path = root / relative
    if any(
        (root / Path(*relative.parts[:i])).is_symlink() for i in range(1, len(relative.parts) + 1)
    ):
        raise ValueError("symlink member")
    return path


def checked_rows(root):
    protocol = json.loads((root / "protocol.json").read_text())
    if not protocol["complete"] or sha256(root / "results.jsonl") != protocol["results_sha256"]:
        raise ValueError("incomplete or changed result stream")
    for name, digest in protocol["source"].items():
        if sha256(local_member(root / "source", name)) != digest:
            raise ValueError("source differs")
    problems, originals, bindings = {}, {}, []
    for capture in protocol["captures"]:
        path = Path(capture["path"])
        if sha256(path / "capture.json") != capture["sha256"]:
            raise ValueError("capture differs")
        index = json.loads((path / "capture.json").read_text())
        if not index["complete"]:
            raise ValueError("incomplete input capture")
        for record in index["matrices"]:
            key = (index["variant"], record["case"], record["tick"])
            target = local_member(path, record["matrix"])
            if key in problems or sha256(target) != record["sha256"]:
                raise ValueError("duplicate or changed problem")
            problems[key] = Problem.load(target)
            with np.load(target, allow_pickle=False) as old:
                originals[key] = assess(problems[key], old["original_x"], old["original_y"])
            bindings.append(
                {"variant": key[0], "case": key[1], "tick": key[2], "sha256": record["sha256"]}
            )
    if protocol["assignments"] != bindings:
        raise ValueError("assignment closure differs")
    expected = {
        (*key, method, repetition)
        for key in problems
        for method in protocol["methods"]
        for repetition in range(protocol["repetitions"])
    }
    digests = {(b["variant"], b["case"], b["tick"]): b["sha256"] for b in bindings}
    rows, seen = [], set()
    for line in (root / "results.jsonl").read_text().splitlines():
        row = json.loads(line)
        key = (row["variant"], row["case"], row["tick"])
        full = (*key, row["method"], row["repetition"])
        if full not in expected or full in seen or row["problem_sha256"] != digests[key]:
            raise ValueError("unexpected or duplicate result")
        seen.add(full)
        if row["original_quality"] != originals[key]:
            raise ValueError("original diagnostic differs")
        if "error" not in row:
            path = local_member(root, row["solution"])
            if sha256(path) != row["solution_sha256"]:
                raise ValueError("solution differs")
            with np.load(path, allow_pickle=False) as data:
                quality = assess(problems[key], data["x"], data["y"])
            if quality != row["quality"]:
                raise ValueError("recomputed diagnostic differs")
            times = [row[k] for k in ("setup_s", "solve_s", "total_s")]
            if not all(np.isfinite(t) and t >= 0 for t in times):
                raise ValueError("invalid timing")
        rows.append(row)
    if seen != expected or len(rows) != protocol["rows"]:
        raise ValueError("incomplete result denominator")
    return protocol, rows


def summarize(roots):
    groups, originals, best, checked = defaultdict(list), {}, {}, []
    for root in roots:
        protocol, rows = checked_rows(root)
        checked.append(
            {
                "path": str(root),
                "protocol_sha256": sha256(root / "protocol.json"),
                "rows": len(rows),
                "versions": protocol["versions"],
            }
        )
        for row in rows:
            package = {
                "piqp_dense": "piqp",
                "proxqp_dense": "proxsuite",
                "daqp_dense": "daqp",
                "clarabel_sparse": "clarabel",
            }.get(row["method"], "osqp")
            method = f"{row['method']}@{protocol['versions'][package]}"
            groups[method].append(row)
            key = (row["variant"], row["case"], row["tick"])
            original = (row["original_accepted"], row["original_status"], row["original_quality"])
            if key in originals and originals[key] != original:
                raise ValueError("original results disagree across environments")
            originals[key] = original
            if row["solver_success"] and row["quality"]["quality_pass"]:
                value = row["quality"]["objective"]
                best[key] = min(best.get(key, value), value)
    summaries = {}
    for method, rows in groups.items():
        passing = [r for r in rows if r["solver_success"] and r["quality"]["quality_pass"]]
        times = [r["total_s"] * 1000 for r in rows if "total_s" in r]
        by_problem = defaultdict(list)
        for r in rows:
            by_problem[(r["variant"], r["case"], r["tick"])].append(r)
        gaps = [
            (r["quality"]["objective"] - best[(r["variant"], r["case"], r["tick"])])
            / max(1, abs(best[(r["variant"], r["case"], r["tick"])]))
            for r in passing
        ]
        summaries[method] = {
            "problems": len(by_problem),
            "trials": len(rows),
            "solver_successes": sum(r["solver_success"] for r in rows),
            "original_constraints_pass": sum(
                r["quality"]["original_constraints_pass"] for r in rows
            ),
            "quality_and_status_pass": len(passing),
            "all_repetitions_pass": sum(
                all(r["solver_success"] and r["quality"]["quality_pass"] for r in rs)
                for rs in by_problem.values()
            ),
            "originally_rejected_problems": sum(
                not rs[0]["original_accepted"] for rs in by_problem.values()
            ),
            "originally_rejected_all_repetitions_pass": sum(
                not rs[0]["original_accepted"]
                and all(r["solver_success"] and r["quality"]["quality_pass"] for r in rs)
                for rs in by_problem.values()
            ),
            "statuses": dict(Counter(r.get("status", r.get("error")) for r in rows)),
            "total_ms": dict(
                zip(
                    ("p50", "p95", "p99", "maximum"),
                    [float(x) for x in np.percentile(times, [50, 95, 99, 100])],
                    strict=True,
                )
            ),
            "over_20ms": sum(t > 20 for t in times),
            "max_relative_objective_gap_among_screened": max(gaps, default=None),
            "failures": [
                {k: r.get(k) for k in ("variant", "case", "tick", "status", "quality", "error")}
                for r in rows
                if r["repetition"] == 0
                and not (r["solver_success"] and r["quality"]["quality_pass"])
            ],
        }
    return {
        "schema": "ricci.numerics04.audit.v1",
        "benchmarks": checked,
        "unique_problems": len(originals),
        "original_accepted": sum(v[0] for v in originals.values()),
        "original_constraints_pass": sum(
            v[2]["original_constraints_pass"] for v in originals.values()
        ),
        "original_quality_pass": sum(v[2]["quality_pass"] for v in originals.values()),
        "original_statuses": dict(Counter(v[1] for v in originals.values())),
        "methods": summaries,
        "limits": [
            "Exposed development problems selected by fixed rules, not an iid workload sample.",
            "Floating-point KKT screening and cross-solver objective agreement are not formal optimality bounds.",
            "Host timing includes interface/setup/solve but excludes independent checking and upstream policy work.",
            "No altered command, fresh confirmation or physical robot trial is represented.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise ValueError("audit output exists")
    write_json(args.out, summarize([p.resolve() for p in args.roots]))


if __name__ == "__main__":
    main()

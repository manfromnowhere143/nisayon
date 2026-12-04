"""Compare frozen captured QPs; no policy or physical plant is executed."""

import argparse
import importlib.metadata
import json
import os
import platform
import random
import shutil
import sys
import time
from pathlib import Path

import numpy as np
from experiments.ricci_brain02.evidence import sha256, write_json

from .quality import Problem, assess
from .solvers import METHODS, solve


def run(captures, out, methods, repetitions=3):
    out.mkdir(parents=True, exist_ok=False)
    frozen = out / "source"
    frozen.mkdir()
    for source in sorted(Path(__file__).parent.iterdir()):
        if source.is_file() and source.suffix in (".py", ".md", ".toml", ".lock"):
            shutil.copyfile(source, frozen / source.name)
    versions = {}
    for name in ("numpy", "scipy", "osqp", "piqp", "proxsuite", "daqp", "clarabel"):
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    assignments = []
    for root in captures:
        data = json.loads((root / "capture.json").read_text())
        if not data["complete"]:
            raise ValueError("incomplete capture")
        for record in data["matrices"]:
            path = root / record["matrix"]
            if path.name != record["matrix"] or sha256(path) != record["sha256"]:
                raise ValueError("matrix identity differs")
            assignments.append((data["variant"], record, path))
    protocol = {
        "schema": "ricci.numerics04.benchmark.v1",
        "complete": False,
        "captures": [{"path": str(p), "sha256": sha256(p / "capture.json")} for p in captures],
        "methods": methods,
        "repetitions": repetitions,
        "order_seed": 147,
        "versions": versions,
        "python": sys.version,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "thread_environment": {
            k: os.environ.get(k)
            for k in ("OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OMP_NUM_THREADS")
        },
        "source": {p.name: sha256(p) for p in sorted(frozen.iterdir())},
        "assignments": [
            {"variant": v, "case": r["case"], "tick": r["tick"], "sha256": r["sha256"]}
            for v, r, _ in assignments
        ],
        "scope": "Exposed recorded computation; numerical diagnostics, no altered physical future.",
    }
    write_json(out / "protocol.json", protocol)
    # Warm-up does not require pytest or import the test suite in the old environment.
    warmup = Problem(
        np.eye(2),
        np.array([-2.0, 1.0]),
        np.eye(2),
        np.full(2, -1.0),
        np.ones(2),
        np.full(2, 0.001),
        np.zeros(2),
    )
    for method in methods:
        result = solve(warmup, method)
        if not result.success or not assess(warmup, result.x, result.y)["quality_pass"]:
            raise ValueError(f"warm-up control failed: {method}, {result.status}")
    rng = random.Random(147)
    started = time.perf_counter()
    count, errors = 0, 0
    witnesses = out / "solutions"
    witnesses.mkdir()
    with (out / "results.jsonl").open("x") as stream:
        for position, (variant, record, path) in enumerate(assignments):
            problem = Problem.load(path)
            with np.load(path, allow_pickle=False) as old:
                original = assess(problem, old["original_x"], old["original_y"])
            methods_in_order = list(methods)
            rng.shuffle(methods_in_order)
            for method in methods_in_order:
                for repetition in range(repetitions):
                    row = {
                        "variant": variant,
                        "case": record["case"],
                        "tick": record["tick"],
                        "problem_sha256": record["sha256"],
                        "method": method,
                        "repetition": repetition,
                        "original_accepted": record["original_accepted"],
                        "original_status": record["original_status"],
                        "original_quality": original,
                    }
                    try:
                        solution = solve(problem, method)
                        quality = assess(problem, solution.x, solution.y)
                        target = witnesses / f"{count:06d}.npz"
                        np.savez_compressed(target, x=solution.x, y=solution.y)
                        row.update(
                            status=solution.status,
                            solver_success=solution.success,
                            iterations=solution.iterations,
                            setup_s=solution.setup_s,
                            solve_s=solution.solve_s,
                            total_s=solution.total_s,
                            quality=quality,
                            solution=str(target.relative_to(out)),
                            solution_sha256=sha256(target),
                        )
                    except Exception as error:
                        errors += 1
                        row.update(
                            error=f"{type(error).__name__}: {error}",
                            solver_success=False,
                            quality={"quality_pass": False, "original_constraints_pass": False},
                        )
                    stream.write(json.dumps(row, allow_nan=False) + "\n")
                    count += 1
            stream.flush()
            if position % 50 == 0:
                print(
                    json.dumps(
                        {
                            "problems": position + 1,
                            "total": len(assignments),
                            "rows": count,
                            "errors": errors,
                        }
                    ),
                    flush=True,
                )
    protocol.update(
        complete=True,
        wall_s=time.perf_counter() - started,
        results_sha256=sha256(out / "results.jsonl"),
        rows=count,
        errors=errors,
    )
    write_json(out / "protocol.json", protocol)
    return protocol


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captures", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--methods", nargs="+", choices=METHODS, default=list(METHODS))
    args = parser.parse_args()
    run([p.resolve() for p in args.captures], args.out.resolve(), args.methods)


if __name__ == "__main__":
    main()

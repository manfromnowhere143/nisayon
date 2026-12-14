"""Conventional comparison using the supplied direct observations and SciPy HiGHS.

Use after panel review. The assignment and trajectory checker belongs to the
reader. This script compares optimization with the same retained information.
"""

import argparse
import json
import math
import time
from fractions import Fraction
from pathlib import Path

import numpy as np
import scipy
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

from nisayon.engine.io import decode_json
from nisayon.engine.lift_panels import SCHEMA
from nisayon.qualification.bundle import _read_bundle

from .ordinary import trace


def solve(x, baseline, cost, radius):
    """One binary choice per distinguishable set and one integer-valued loss per reset."""
    n, k = len(x), len(cost[0])
    ends = sorted({v + d for v in x for d in (-radius, radius)})
    points = ends + [(a + b) / 2 for a, b in zip(ends, ends[1:], strict=False)]
    groups = sorted(
        {tuple(i for i, v in enumerate(x) if abs(v - p) <= radius) for p in points} - {()}
    )
    cols = n + k * len(groups)
    entries = []
    bounds = []
    for j, group in enumerate(groups):
        first = n + k * j
        # Exactly one action for each observed set, including singleton endpoints.
        for a in range(k):
            entries.append((len(bounds), first + a, 1))
        bounds.append((1, 1))
        for i in group:
            entries.append((len(bounds), i, 1))
            for a, c in enumerate(cost[i]):
                entries.append((len(bounds), first + a, -c))
            bounds.append((0, np.inf))
    row, col, value = zip(*entries, strict=True)
    matrix = coo_matrix((value, (row, col)), shape=(len(bounds), cols)).tocsc()
    limits = Bounds(np.zeros(cols), np.r_[np.full(n, np.inf), np.ones(cols - n)])
    objective = np.r_[np.ones(n), np.zeros(cols - n)]
    constraints = LinearConstraint(matrix, *zip(*bounds, strict=True))
    sol = milp(
        objective,
        integrality=1 - objective,
        bounds=limits,
        constraints=constraints,
        options={"mip_rel_gap": 0.0, "time_limit": 30.0},
    )
    if not sol.success or sol.mip_gap > 1e-9:
        raise RuntimeError("no checked integer optimum: " + str(sol.message))
    values = sol.x[n:].reshape(-1, k)
    chosen = values.argmax(axis=1).tolist()
    if not np.allclose(values, np.eye(k)[chosen], atol=1e-6, rtol=0):
        raise ValueError("fractional assignment")
    # Re-evaluate the choices as integers. Do not round a fractional bound into a proof.
    losses = [
        max(cost[i][a] for a, g in zip(chosen, groups, strict=True) if i in g) for i in range(n)
    ]
    if not all(
        math.isclose(sum(losses), t, abs_tol=1e-5, rel_tol=0) for t in (sol.fun, sol.mip_dual_bound)
    ):
        raise ValueError("objective or dual bound disagrees")
    return dict(
        radius=str(radius),
        violations=sum(c > b for c, b in zip(losses, baseline, strict=True)),
        saving=sum(max(0, b - c) for c, b in zip(losses, baseline, strict=True)),
    )


def table(data):
    plan = decode_json(data["evidence/frozen.json"])
    arms = plan["order"][:6]
    xs, base, options = [], [], []
    for s in plan["condition_seeds"]["transfer"]:
        controls = [decode_json(data[f"evidence/transfer/{s}-{arm}.json"]) for arm in arms]
        xs.append(Fraction(controls[0]["rows"][0][0][0]))
        _, _, _, calls, updates = trace(controls[0])
        base.append(updates)
        row = []
        for r in controls[1:]:
            _, _, ok, steps, sends = trace(r)
            row.append(sends if ok and steps <= calls and sends <= updates else None)
        options.append(row)
    penalty = 1 + sum(base)
    costs = [
        [b + penalty if value is None else value for value in row]
        for b, row in zip(base, options, strict=True)
    ]
    return xs, base, costs


def compare(bundle, pin):
    _, data, actual = _read_bundle(bundle, schema=SCHEMA, identity_field="protocol_sha256")
    if actual != pin:
        raise ValueError("wrong archive")
    start = time.perf_counter_ns()
    xs, base, cost = table(data)
    build = time.perf_counter_ns() - start
    radii = sorted({abs(u - v) / 2 for u in xs for v in xs})
    # Challenge both ends of each claimed plateau. A step can only occur
    # when two closed intervals first touch. A hidden interior change
    # cannot be undone since the best loss is nondecreasing.
    report = decode_json(data["assessment.json"])["diagnostic"]["frontier"]
    starts = [radii.index(Fraction(s["radius"])) for s in report]
    if starts != sorted(set(starts)) or starts[0] != 0:
        raise ValueError("invalid frontier")
    answers = []
    start = time.perf_counter_ns()
    for i, stop in enumerate([*starts[1:], len(radii)]):
        for pos in sorted({starts[i], stop - 1}):
            r = solve(xs, base, cost, radii[pos])
            if any(r[k] != report[i][k] for k in ("violations", "saving")):
                raise ValueError(f"ordinary result differs: {r}")
            answers.append(r)
    return dict(
        sha256=pin,
        scipy=scipy.__version__,
        numpy=np.__version__,
        trace_ns=build,
        compare_ns=time.perf_counter_ns() - start,
        critical_radii=len(radii),
        answers=answers,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    print(json.dumps(compare(args.packet, args.sha256), indent=2))


if __name__ == "__main__":
    main()

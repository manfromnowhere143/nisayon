"""Retrospective feasibility check for the three terminal veto sequences.

Only the replay uses a profile hook. The alternative vectors never enter the
controller. Check every saved inequality with rational arithmetic, including
the original per-row tolerance, independently of the search algorithm.
"""

import argparse
import gzip
import sys
from fractions import Fraction
from math import inf
from pathlib import Path

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import canonical_bytes, digest

from ..ricci_timing.review import checked

STOPS = {10: [379, 380, 381], 11: [379, 380, 381], 15: [347, 348, 349]}


def verify_ankle(fields):
    """Bind the observed column to the installed joint and its braking bound."""
    m = fields["m"]
    joint = m.joint("right_ankle_roll_joint").id
    dof, pos = int(m.jnt_dofadr[joint]), int(m.jnt_qposadr[joint])
    same([m.nv, dof, pos], [35, 17, 18], "changed joint mapping")
    q, v = fields["q"][pos], fields["v"][dof]
    bound = 2 * (m.jnt_range[joint, 0] + 0.01 - q - v * 0.15) / 0.15**2
    require(-150 < bound == fields["lower"][-18], "changed braking bound")


def capture(packet, ticks):
    from ..ricci_state import trial, worker

    # The worker invokes at most one whole-body solve per job. Copy the
    # original unscaled arrays at function return, before releasing the frame.
    current = None
    solver_code = None
    captured = {}

    def observe(frame, event, result):
        nonlocal current, solver_code
        if frame.f_code is worker.Instrument.compute.__code__:
            if event == "call":
                current = frame.f_locals["job"]["tick"]
                # The contact adapter loads its own variant of the controller.
                solver_code = frame.f_locals["self"].solver.solve.__code__
            elif event == "return":
                current = None
        if (
            event == "return"
            and current in ticks
            and frame.f_code is solver_code
            and result is not None
        ):
            fields = frame.f_locals
            verify_ankle(fields)
            require(current not in captured, "second solve")
            captured[current] = {
                "matrix": fields["all_constraints"].tolist(),
                "lower": [None if x == -inf else float(x) for x in fields["lower"]],
                "upper": [None if x == inf else float(x) for x in fields["upper"]],
                "tolerance": fields["tolerances"],
                "candidate": fields["result"].x.tolist(),
            }

    require(sys.getprofile() is None, "existing profiler")
    try:
        sys.setprofile(observe)
        trial.controlled(packet["record"]["spec"], packet)
    finally:
        sys.setprofile(None)
    same(list(captured), ticks, "missed terminal proposal")
    return captured


def search(problem):
    import numpy as np
    from scipy.optimize import linprog

    matrix = np.asarray(problem["matrix"])
    lo = np.array([-inf if x is None else x for x in problem["lower"]])
    hi = np.array([inf if x is None else x for x in problem["upper"]])
    eq = lo == hi
    low, high = ~eq & np.isfinite(lo), ~eq & np.isfinite(hi)
    # Search the original rows without expanding them by the tolerances.
    result = linprog(
        np.zeros(matrix.shape[1]),
        A_ub=np.vstack([-matrix[low], matrix[high]]),
        b_ub=np.r_[-lo[low], hi[high]],
        A_eq=matrix[eq],
        b_eq=hi[eq],
        bounds=(None, None),
        method="highs",
    )
    require(result.success, "no witness found, feasibility unresolved")
    return result.x.tolist()


def violations(problem, vector):
    values = list(map(Fraction, vector))
    rows = zip(
        problem["matrix"], problem["lower"], problem["upper"], problem["tolerance"], strict=True
    )
    ratios = []
    for row, lo, hi, tol in rows:
        require(tol > 0 and (lo is not None or hi is not None), "bad bounds")
        value = sum(Fraction(a) * x for a, x in zip(row, values, strict=True) if a)
        below = 0 if lo is None else Fraction(lo) - value
        above = 0 if hi is None else value - Fraction(hi)
        ratios.append(max(0, below, above) / Fraction(tol))
    return ratios


def worst(problem, vector):
    ratios = violations(problem, vector)
    peak = max(ratios)
    return ratios.index(peak), peak


def review(data, replay=False):
    from .check import BASE, FRESH_INDEX

    same(data["panel"], FRESH_INDEX, "wrong enrollment")
    index = checked(BASE / "confirmation/index.json", FRESH_INDEX)
    results = []
    used = set()
    for i, ticks in STOPS.items():
        packet = checked(BASE / f"confirmation/{i:02}.json.gz", index["trials"][i])
        jobs = [j for j, _, _ in packet["jobs"][-3:]]
        same([j["tick"] for j in jobs], ticks, "wrong terminal jobs")
        replayed = capture(packet, ticks) if replay else {}
        for job in jobs:
            tick = job["tick"]
            same(job["reasons"], ["infeasible"], "different veto")
            key = data["trial"][str(i)][str(tick)]
            item = data["problems"][key]
            problem = item["rows"]
            same(digest(problem), key, "wrong problem")
            if replay:
                same(replayed[tick], problem, "changed constraints or proposal")
            candidate = problem["candidate"]
            ratios = violations(problem, candidate)
            row = len(ratios) - 18
            same([j for j, ratio in enumerate(ratios) if ratio > 1], [row], "wrong failed rows")
            unit = [0.0] * len(candidate)
            unit[17] = 1.0
            same(problem["matrix"][row], unit, "changed joint column")
            same(problem["tolerance"][row], 0.001, "changed tolerance")
            require(candidate[17] < problem["lower"][row], "wrong bound")
            bad = ratios[row]
            _, good = worst(problem, item["witness"])
            require(bad > 1 and good <= 1, "unsupported distinction")
            require(abs(float(bad) - job["residual"]) < 1e-8, "different recorded residual")
            used.add(key)
            results.append([i, tick, row, float(bad), float(good)])
    same(sorted(used), sorted(data["problems"]), "unused witness")
    require(len(used) == 6, "changed number of distinct cases")
    return results


def collect():
    from .check import BASE, FRESH_INDEX

    panel = checked(BASE / "confirmation/index.json", FRESH_INDEX)
    problems, trial = {}, {}
    for i, ticks in STOPS.items():
        packet = checked(BASE / f"confirmation/{i:02}.json.gz", panel["trials"][i])
        trial[str(i)] = {}
        for tick, rows in capture(packet, ticks).items():
            key = digest(rows)
            trial[str(i)][str(tick)] = key
            if key not in problems:
                problems[key] = {"rows": rows, "witness": search(rows)}
    return {"panel": FRESH_INDEX, "trial": trial, "problems": problems}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--save", type=Path)
    args = cli.parse_args()
    if args.save:
        data = collect()
        results = review(data)
        with args.save.open("xb") as stream:
            stream.write(gzip.compress(canonical_bytes(data), mtime=0))
    else:
        from .check import BASE, CONSTRAINTS

        results = review(checked(BASE / "constraints.json.gz", CONSTRAINTS))
    for line in results:
        print(*line)

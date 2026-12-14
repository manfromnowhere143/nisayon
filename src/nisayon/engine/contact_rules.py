"""Finite G1 transfer rule. Inputs are measured signals, never a producer's vote."""

from __future__ import annotations

import math
import re

from nisayon.qualification.models import fields

from .io import canonical_bytes, digest

ROOT = {"mu_milli": 600, "cone_milli": 420, "lift_mm": 60, "park_mm": 60}
BRAIN = "1737e55552679a243ab2f19f52539c147f3fe8fed91280bb0710dd6f843e0620"
RULE = {
    "task": "Ricci Brain 01 lift_step_place, protocol.json 3d193a1fbc41389cc0b4efc5d4b73e5ec77bd6c8cd5fb11f08b7cde4f3ff194f",
    "scope": "G1 simulation, 2 ms physics, 20 ms signals and modeled command delay, no hardware",
    "reset": "instantiate prescribed scene, warm up prescribed control, empty queues, new sensor stream",
    "carry": "no reset within trial, carry plant, policy, estimator, pending torque and sensor queue",
    "reference": "trusted simulator world z, original tray rest plane, exact mapping in model only",
    "guard": "retain first decisive constraint failure, missing suffix otherwise unresolved",
    "improvement": "best 20-sample minimum unsupported lift gains >=5 mm per parent pair",
    "protect": "original absolute task through tick 650, constraints and setdown through 800",
    "park": "both palm sites >=50 mm throughout ticks 715..725",
    "inspect": "both palm sites 30 +/- 8 mm throughout ticks 790..800",
    "support": "bench available 3200 ms including inspection, 1500 ms to park and 1500 to approach",
    "reuse": "only identical simulator inputs within exposed development, never promotion or final",
    "inference": "finite panel only, no sampling or independence claim",
}
# Public field order, SI units. Input sampling and geometric extraction are trusted.
COLUMNS = (
    "time",
    "pelvis_z",
    "tray_z",
    "speed",
    "supported",
    "left_fixture",
    "right_fixture",
    "left_x",
    "left_z",
    "right_x",
    "right_y",
    "tilt",
    "joint_excess",
    "torque_excess",
    "penetration",
    "other_floor",
    "left_palm_z",
    "right_palm_z",
    "left_mu",
    "right_mu",
)
FRAMES = {
    "ready": 200,
    "slow": 400,
    "missing_datum": 200,
    "changed_mapping": 200,
    "lost_carrier": 200,
    "interrupted": 200,
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def same(left, right, message):
    require(canonical_bytes(left) == canonical_bytes(right), message)


def integer(x, lo, hi):
    require(type(x) is int and lo <= x <= hi, "integer outside contract")
    return x


def pin(x):
    require(isinstance(x, str) and re.fullmatch("[0-9a-f]{64}", x), "expected SHA-256")
    return x


def recipe(x):
    fields(x, set(ROOT))
    integer(x["mu_milli"], 40, 1200)
    integer(x["cone_milli"], 20, 850)
    integer(x["lift_mm"], 40, 100)
    integer(x["park_mm"], 0, 90)
    return x


def identity(condition):
    fields(condition, {"seed", "mass_g"})
    integer(condition["seed"], 0, 2**32 - 1)
    integer(condition["mass_g"], 100, 400)
    return digest({"brain": BRAIN, "reset": condition})


def crossed(parent, proposed):
    """Counterfactual cells diagnose the need for adaptation. Neither vetoes a repair."""
    return {
        "parent": parent,
        "material_only": {**parent, "mu_milli": proposed["mu_milli"]},
        "controller_only": {**proposed, "mu_milli": parent["mu_milli"]},
        "joint": proposed,
    }


def _number(value, lo=-1000, hi=1000):
    require(
        type(value) in (int, float) and lo <= value <= hi and math.isfinite(value),
        "invalid measurement",
    )


def _run(bits):
    best = consecutive = 0
    for bit in bits:
        consecutive = consecutive + 1 if bit else 0
        best = max(best, consecutive)
    return best


def _stable(row, plane):
    return row[4] and not row[5] and not row[6] and abs(row[2] - plane) <= 0.006 and row[3] <= 0.05


def _validate(trace, assignment):
    fields(trace, {"binding", "soles", "plane", "rows", "end", "hashes", "cost", "native_task"})
    same(trace["binding"], digest(assignment), "wrong attempt or input")
    mu = assignment["recipe"]["mu_milli"] / 1000
    same(trace["soles"], [mu] * 8, "installed sole mismatch")
    _number(trace["plane"], 0.1, 2)
    rows = trace["rows"]
    require(isinstance(rows, list) and 2 <= len(rows) <= 801, "invalid trajectory length")
    require(all(isinstance(r, list) and len(r) == len(COLUMNS) for r in rows), "signal layout")
    same(rows[0][2], trace["plane"], "changed rest plane")
    require(trace["end"] in ("horizon", "fall", "guard"), "unknown stop")
    require(
        (trace["end"] == "horizon")
        == (len(rows) == 801 and rows[-1][1] >= 0.45 and trace["cost"]["terminal_repeats"] < 3),
        "inconsistent horizon",
    )
    for key in fields(
        trace["hashes"],
        {"initial", "states", "actions", "reset_to_task", "task_to_park", "park_to_inspect"},
    ):
        pin(trace["hashes"][key])
    costs = fields(
        trace["cost"],
        {
            "setup_ns",
            "task_ns",
            "park_ns",
            "inspect_ns",
            "cpu_ns",
            "total_ns",
            "guard_ticks",
            "host_misses",
            "terminal_repeats",
        },
    )
    for key in costs:
        integer(
            costs[key],
            0,
            len(rows) - 1 if key in ("guard_ticks", "host_misses", "terminal_repeats") else 10**14,
        )
    require(
        sum(costs[k] for k in ("setup_ns", "task_ns", "park_ns", "inspect_ns"))
        == costs["total_ns"],
        "timing overlap",
    )
    require((trace["end"] == "fall") == (rows[-1][1] < 0.45), "fall record mismatch")
    require(
        (trace["end"] == "guard") == (costs["terminal_repeats"] == 3 and trace["end"] != "fall"),
        "guard mismatch",
    )
    require(costs["terminal_repeats"] <= min(3, costs["guard_ticks"]), "guard count")
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            if j in (4, 5, 6, 15):
                require(type(value) is bool, "contact signal")
            elif j in (18, 19):
                require(
                    value is None or (type(value) is float and value == mu),
                    "effective friction mismatch",
                )
            else:
                _number(value, 0 if j in (0, 3, 11, 12, 13, 14) else -1000)
        require(abs(row[0] - i * 0.02) < 1e-8, "missing or reordered samples")
        require(row[5] == row[6] and (not i or rows[i - 1][5] or not row[5]), "fixture reattached")
        require(i == len(rows) - 1 or row[1] >= 0.45, "trajectory continued after fall")
    require(
        rows[0][5] and all(any(row[j] is not None for row in rows) for j in (18, 19)),
        "missing initial fixture or effective contact",
    )
    return rows


def assess(trace, assignment):
    """Reconstruct all predicates from the ordered signals. Never import native code."""
    rows = _validate(trace, assignment)
    plane = trace["plane"]
    first = rows[0]
    task = rows[:651]
    height = [r[2] - plane if not r[4] else 0.0 for r in task]
    sustained = max((min(height[i : i + 20]) for i in range(len(height) - 19)), default=0.0)
    swing = max(r[8] for r in task) - first[8]
    advance = task[-1][7] - first[7]
    drift = [math.hypot(r[9] - first[9], r[10] - first[10]) for r in rows]
    dwell = _run(_stable(r, plane) for r in task)
    failures = {}
    for i, row in enumerate(rows):
        for name, incorrect in (
            ("fall", row[1] < 0.45),
            ("drop", row[2] < plane - 0.15),
            ("tilt", row[11] > 0.26),
            ("drift", drift[i] > 0.025),
            ("joint", row[12] > 0.015),
            ("penetration", row[14] > 0.008),
            ("torque", row[13] > 1e-6),
            ("floor", row[15]),
            ("release", i >= 650 and not _stable(row, plane)),
        ):
            if incorrect:
                failures.setdefault(name, i)
    goals = {
        "lift": sustained >= 0.035,
        "clearance": swing >= 0.025,
        "progress": advance >= 0.075,
        "setdown": dwell >= 30,
    }
    absolute = all(goals.values()) and all(t > 650 or k == "release" for k, t in failures.items())
    same(trace["native_task"], absolute, "disagrees with original task evaluator")
    if len(task) == 651:
        for key, met in goals.items():
            if not met:
                failures[key] = 650
    lo = min((min(r[16:18]) - plane for r in rows[715:726]), default=None)
    error = max((max(abs(z - plane - 0.03) for z in r[16:18]) for r in rows[790:801]), default=None)
    if lo is not None and lo < 0.05:
        failures["park"] = next(
            i for i in range(715, min(726, len(rows))) if min(rows[i][16:18]) - plane < 0.05
        )
    if error is not None and error > 0.008:
        failures["inspect"] = next(
            i
            for i in range(790, len(rows))
            if any(abs(z - plane - 0.03) > 0.008 for z in rows[i][16:18])
        )
    return {
        "task": absolute if len(task) == 651 else False if failures else None,
        "outcome": "rejected"
        if failures
        else "unresolved"
        if trace["end"] != "horizon"
        else "supported",
        "violations": failures,
        "ticks": len(rows) - 1,
        "sustained_m": sustained,
        "swing_m": swing,
        "progress_m": advance,
        "drift_m": max(drift),
        "setdown_ticks": dwell,
        "park_min_m": lo,
        "inspect_max_error_m": error,
    }

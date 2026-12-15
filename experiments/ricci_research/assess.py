"""Finite development comparisons. A failed assignment cannot disappear from a summary."""

from collections import Counter, defaultdict
from dataclasses import asdict
from itertools import combinations_with_replacement, product
from statistics import mean

from nisayon.engine.io import canonical_bytes
from nisayon.engine.predictive import assess_predictive_sufficiency

from . import finger, pair, panel


def _coverage(rows, assignments):
    if canonical_bytes([r["case"] for r in rows]) != canonical_bytes(
        [asdict(c) for c in assignments]
    ):
        raise ValueError("incomplete, reordered or wrong assignments")
    if any(type(row["completed"]) is not bool for row in rows):
        raise ValueError("missing outcome")


def _flips(rows):
    paired = defaultdict(dict)
    for row in rows:
        key = row["case"].copy()
        step = key.pop("step_us")
        paired[canonical_bytes(key)][step] = row["completed"]
    return sum(by_step[500] != by_step[1000] for by_step in paired.values())


def gauge(actions):
    """Smallest closed error interval admitting a reading with no shared action."""
    lengths = sorted(actions)
    if not lengths:
        raise ValueError("missing length menu")
    blocked = []
    for lo, hi in combinations_with_replacement(lengths, 2):
        group = [k for k in lengths if lo <= k <= hi]
        if not set.intersection(*(actions[k] for k in group)):
            blocked.append((hi - lo, lo + hi, group))
    if not blocked:
        return {"status": "shared_without_measurement"}
    width, total, group = min(blocked)
    return {
        "status": "insufficient_even_if_exact" if width == 0 else "ambiguous_at_bound",
        "critical_radius_mm": width / 2,
        "reading_mm": total / 2,
        "compatible_mm": group,
    }


def finger_results(rows):
    _coverage(rows, finger.assignments())
    table = defaultdict(list)
    for r in rows:
        c = r["case"]
        checks = [
            min(r["minimum_m"]) >= 0.006,
            r["peak_m"] <= 0.011,
            max(r["release_m"]) <= 0.0005,
            max(r["release_rad"]) <= 0.02,
            abs(r["final_rail_m"]) <= 0.0005,
        ]
        if r["completed"] != all(checks) or r["samples"] != finger.END_US // c["step_us"] + 1:
            raise ValueError("inconsistent sample predicate")
        table[c["job"], c["length_mm"], c["servo"], c["offset_mm"]].append(r)
    jobs = {}
    passing = {}
    for job in finger.JOBS:
        passing[job] = {}
        for length in finger.LENGTHS:
            actions = set()
            for servo in finger.SERVOS:
                cells = {
                    str(offset): table[job, length, servo, offset] for offset in finger.OFFSETS
                }
                losses = {
                    str(i): {k: int(not cell[i]["completed"]) for k, cell in cells.items()}
                    for i in range(8)
                }
                answer = assess_predictive_sufficiency(
                    losses,
                    admissibility={i: dict.fromkeys(r, "admissible") for i, r in losses.items()},
                    regret_tolerance=0,
                    absolute_loss_ceiling=0,
                )
                offsets = {k for k, cell in cells.items() if all(r["completed"] for r in cell)}
                if set(answer["candidate_actions"]) != offsets:
                    raise ValueError("finite reader disagreement")
                actions.update((servo, int(k)) for k in offsets)
            passing[job][length] = actions
        jobs[job] = {
            "admitted": {str(k): sorted(v) for k, v in passing[job].items()},
            "gauge": gauge(passing[job]),
        }
    both = {
        length: set(product(*(q[length] for q in passing.values()))) for length in finger.LENGTHS
    }
    return {
        "trials": len(rows),
        "completed": sum(r["completed"] for r in rows),
        "resolution_flips": _flips(rows),
        "jobs": jobs,
        "gauge_for_both": gauge(both),
        "fixed_length_with_reposition_mm": [k for k, v in both.items() if v],
        "same_servo_mm": [k for k, v in both.items() if any(a[0] == b[0] for a, b in v)],
        "without_reposition_mm": [
            k for k, v in both.items() if any(a[1] == b[1] == 0 for a, b in v)
        ],
        "jobs_with_free_length_choice": sum(any(q.values()) for q in passing.values()),
    }


def palm_results(packet):
    rows = packet["records"]
    _coverage(rows, panel.cases(packet["support"]))
    result = {}
    for mode in pair.MODES:
        cells = [r for r in rows if r["case"]["mode"] == mode]
        if not cells:
            continue
        for r in cells:
            if len(r["operations"]) != 2:
                raise ValueError("missing second operation")
            for op in r["operations"]:
                conditions = (
                    op["dwell_us"] >= 100000
                    and op["peak_m"] <= 0.011
                    and op["fixture_drift_m"] <= 0.003
                    and op["palm_drift_m"] <= 0.005
                    and op["pitch_rad"] <= 0.10
                    and all(op["checks"][k] for k in ("supported", "lifted", "replanted", "clear"))
                )
                if op["completed"] is not conditions:
                    raise ValueError("invalid operation outcome")
            if r["completed"] != all(op["completed"] for op in r["operations"]):
                raise ValueError("inconsistent two-operation outcome")
        losses = Counter(
            k for r in cells for op in r["operations"] for k, v in op["checks"].items() if not v
        )
        result[mode] = {
            "trials": len(cells),
            "first": sum(r["operations"][0]["completed"] for r in cells),
            "both": sum(r["completed"] for r in cells),
            "different_traces": len({r["trace_sha256"] for r in cells}),
            "resolution_flips": _flips(cells),
            "failures_by_operation": dict(losses),
            "mean_abs_work_j": mean(
                sum(sum(op["abs_work_j"]) for op in r["operations"]) for r in cells
            ),
        }
    return result

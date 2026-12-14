"""Which sender can be selected using just the first proposal's first coordinate?

Reanalysis only. Compare two complete paths from each exposed reset. The
uniform information calculation is for ideal choices on this finite list.
"""

import json
from fractions import Fraction
from math import log2

from nisayon.engine.action_regions import check_path
from nisayon.engine.io import decode_json
from nisayon.engine.lift_regions import _measure, _require, _same

from . import exclusion, review_transfer


def _pair(seed, base, other):
    for path, mode, threshold in ((base, "always", 0.0), (other, "alternate", 2.0)):
        _same([path["seed"], path["mode"]], [seed, mode], "wrong path")
        # Always-send is only equivalent to d=0 if even the send bits agree.
        check_path(*([row[i] for row in path["rows"]] for i in range(3)), threshold=threshold)
    for field in ("reset", "context"):
        _same(base[field], other[field], f"changed {field}")
    _same(base["rows"][0], other["rows"][0], "different first step")
    zero, two = (_measure(r)[1] for r in (base, other))
    allowed = [
        d
        for d, m in ((0, zero), (2, two))
        if m["completed"] and m["calls"] <= zero["calls"] and m["updates"] <= zero["updates"]
    ]
    _require(allowed, "even a reset-specific choice fails")
    return dict(seed=seed, x=base["rows"][0][0][0], zero=zero, two=two, allowed=allowed)


def _entropy(p):
    return -p * log2(p) - (1 - p) * log2(1 - p)


def review(path=review_transfer.RESULT / "transfer.nisayon.zip"):
    """Check the premises of the order and interval arguments in ORDER.md."""
    panel, data = exclusion._retained(path)
    rows = []
    for seed in panel["assigned_seeds"]:
        base, other = (
            decode_json(data[f"evidence/transfer/{seed}-{arm}.json"])
            for arm in ("always", "alternate")
        )
        rows.append(_pair(seed, base, other))
    rows.sort(key=lambda r: r["x"])
    zero = [r for r in rows if r["allowed"] == [0]]
    two = [r for r in rows if r["allowed"] == [2]]
    _require(len(two) == 1 and zero, "expected one forced repair")
    pivot = two[0]
    _require(not pivot["zero"]["completed"], "expected a miss at zero")
    saving = pivot["zero"]["updates"] - pivot["two"]["updates"]
    _require(saving > 0, "strict saving unproved")
    left = [r for r in zero if r["x"] < pivot["x"]]
    right = [r for r in zero if r["x"] > pivot["x"] and not r["two"]["completed"]]
    _require(left and right, "missing ordered obstruction")
    x = Fraction(pivot["x"])
    radius, nearest = min((abs(Fraction(r["x"]) - x) / 2, r["seed"]) for r in zero)
    _require(radius > 0, "opposite requirements at one observation")

    # Guaranteeing completion forces a nonincreasing selector to choose
    # two through the pivot. This prefix followed by zero attains the bound.
    late = {}
    for r in rows:
        choice = r["two"] if r["x"] <= pivot["x"] else r["zero"]
        _require(choice["completed"], "no all-complete prefix")
        if choice["calls"] > r["zero"]["calls"]:
            late[str(r["seed"])] = choice["calls"] - r["zero"]["calls"]
    n, forced = len(rows), len(zero) + len(two)
    return {
        "scope": "post hoc, 32 exposed simulated resets, one choice of 0 or 2 per reset",
        "transfer_sha256": exclusion.TRANSFER,
        "deployment_decision": "unresolved",
        "forced_zero": len(zero),
        "forced_two": len(two),
        "either": n - forced,
        "order_witness": [r["seed"] for r in (left[-1], pivot, right[0])],
        "unavoidable_extra_calls_if_monotone_and_complete": late,
        "strict_saving_at_pivot": saving,
        "opposite_pair": [nearest, pivot["seed"]],
        "exclusive_radius": str(radius),
        "uniform_zero_error_bits": {
            "deterministic": _entropy(1 / n),
            "randomized": forced / n * _entropy(1 / forced),
        },
        "resets": rows,
    }


if __name__ == "__main__":
    print(json.dumps(review(), indent=2, allow_nan=False))

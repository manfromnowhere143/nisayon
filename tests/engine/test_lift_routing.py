"""Cross-check order, outcome and information constraints on the exposed Lift panel."""

import itertools
import math
from fractions import Fraction

import pytest

from examples.qualification.lift_threshold import exclusion, ordinary, review_transfer, routing
from nisayon.engine.io import decode_json


@pytest.fixture(scope="module")
def report():
    return routing.review()


def records(data, seed):
    return [
        decode_json(data[f"evidence/transfer/{seed}-{arm}.json"]) for arm in ("always", "alternate")
    ]


def test_all_deterministic_monotone_choices_against_an_ordinary_monitor(report):
    panel, data = exclusion._retained(review_transfer.RESULT / "transfer.nisayon.zip")
    outcomes = {}
    for seed in panel["assigned_seeds"]:
        base, other = records(data, seed)
        base.update(mode="endpoint", threshold=0.0)
        outcomes[seed] = (
            base["rows"][0][0][0],
            ordinary.trace(base)[2:],
            ordinary.trace(other)[2:],
        )
    order = sorted(outcomes, key=lambda s: outcomes[s][0])
    assert len({x[0] for x in outcomes.values()}) == 32
    for row, seed in zip(report["resets"], order, strict=True):
        x, a, b = outcomes[seed]
        assert (row["seed"], row["x"]) == (seed, x)
        assert row["allowed"] == [
            2 * i
            for i, (ok, calls, sent) in enumerate((a, b))
            if ok and calls <= a[1] and sent <= a[2]
        ]
    complete = []
    violations = []
    for cut, reverse in itertools.product(range(len(order) + 1), (False, True)):
        chosen = {s: outcomes[s][1 + ((i < cut) ^ reverse)] for i, s in enumerate(order)}
        bad = [
            s
            for s, (ok, t, u) in chosen.items()
            if not ok or t > outcomes[s][1][1] or u > outcomes[s][1][2]
        ]
        violations.append(len(bad))
        if all(c[0] for c in chosen.values()):
            complete.append({str(s): chosen[s][1] - outcomes[s][1][1] for s in bad})
    assert min(violations) == 1
    delays = report["unavoidable_extra_calls_if_monotone_and_complete"]
    assert delays == {"220017": 2, "220019": 2, "220031": 1}
    assert delays in complete and all(delays.items() <= d.items() for d in complete)


def test_exact_closed_interval_collision_and_free_observations(report):
    rows = report["resets"]
    radius = Fraction(report["exclusive_radius"])
    assert radius == Fraction(635409, 134217728)

    # Intersect the usable-action sets for every possible reading. Closed
    # intervals have maximal coverage at an endpoint of one of the intervals.
    def obstructions(e):
        conflicts = set()
        for r in rows:
            x = Fraction(r["x"]) + e
            possible = [s for s in rows if abs(Fraction(s["x"]) - x) <= e]
            if not set.intersection(*(set(s["allowed"]) for s in possible)):
                conflicts.add(tuple(s["seed"] for s in possible))
        return conflicts

    assert not obstructions(Fraction(math.nextafter(float(radius), 0)))
    assert obstructions(radius) == {(220019, 220026)}
    assert report["order_witness"] == [220019, 220026, 220029]


def test_all_deterministic_assignments_and_randomized_attainment(report):
    rows = report["resets"]
    bits = report["uniform_zero_error_bits"]
    choices = list(itertools.product(*(r["allowed"] for r in rows)))
    assert len(choices) == 4096
    assert {s.count(2) for s in choices} == set(range(1, 14))
    assert bits["deterministic"] == pytest.approx(5 - 31 / 32 * math.log2(31))
    assert report["strict_saving_at_pivot"] == 39
    # Compute the joint table directly, including both actions on every free reset.
    q = [Fraction(1, 20) if len(r["allowed"]) == 2 else int(2 in r["allowed"]) for r in rows]
    marginal = sum(q) / len(rows)
    assert marginal == Fraction(1, 20)
    mi = sum(
        p * math.log2(p / m) for a in q for p, m in [(a, marginal), (1 - a, 1 - marginal)] if p
    ) / len(rows)
    assert bits["randomized"] == pytest.approx(mi)


@pytest.mark.parametrize("change", ["repeat", "context", "reset", "first", "truncated"])
def test_no_silent_endpoint_or_prefix_substitution(change):
    _, data = exclusion._retained(review_transfer.RESULT / "transfer.nisayon.zip")
    base, other = records(data, 220026)
    if change == "repeat":
        # A valid unconditional update can be invalid for d=0.
        base["rows"][1][:2] = base["rows"][0][:2]
    elif change in ("reset", "context"):
        other[change] = "0" * 64
    elif change == "first":
        other["rows"][0][-1] = "0" * 64
    else:
        other["rows"].pop()
    with pytest.raises(ValueError):
        routing._pair(220026, base, other)

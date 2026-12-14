"""Compare exact ordered policies with unrestricted actions on every reading cell."""

import itertools
import random
from fractions import Fraction as F

import pytest

from nisayon.engine.reading_policy import Case, Rule, evaluate, frontier, optimize


def cells(rows, radius):
    endpoints = sorted({r.x + d for r in rows for d in (-radius, radius)})
    points = endpoints + [(a + b) / 2 for a, b in zip(endpoints, endpoints[1:], strict=False)]
    return sorted(
        {tuple(i for i, r in enumerate(rows) if abs(r.x - z) <= radius) for z in points} - {()}
    )


def brute(rows, radius):
    # All observation cells, including nonmaximal overlaps and exact ties.
    blocks = cells(rows, radius)
    best = None
    for picks in itertools.product(range(len(rows[0].costs)), repeat=len(blocks)):
        violation = 0
        saved = 0
        for i, r in enumerate(rows):
            actions = {k for k, S in zip(picks, blocks, strict=True) if i in S}
            if all(r.eligible[k] for k in actions):
                saved += r.baseline - max(r.costs[k] for k in actions)
            else:
                violation += 1
        best = min(best or (len(rows) + 1, 0), (violation, -saved))
    return best


def test_small_tables_include_duplicate_centers_strict_equality_and_failures():
    randomizer = random.Random(512)
    for n, k in ((1, 2), (2, 3), (3, 3), (4, 2)):
        for _ in range(12):
            rows = [
                Case(
                    F(randomizer.randrange(8), 3),
                    7,
                    tuple(randomizer.randrange(1, 8) for _ in range(k)),
                    tuple(bool(randomizer.randrange(2)) for _ in range(k)),
                )
                for _ in range(n)
            ]
            all_scores = []
            radii = sorted({abs(a.x - b.x) / 2 for a in rows for b in rows})
            for radius in radii:
                v, neg = brute(rows, radius)
                rule, result = optimize(rows, radius)
                assert (len(result.violations), result.saving) == (v, -neg)
                assert result.qualifies == (not v and neg < 0)
                assert evaluate(rows, rule, radius) == result
                if not all_scores or all_scores[-1][1:] != (v, -neg):
                    all_scores.append((radius, v, -neg))
            assert frontier(rows) == all_scores


def test_one_row_cannot_pay_twice_or_exchange_a_miss_for_sends():
    rows = [
        Case(F(0), 100, (100, 1), (True, False)),
        Case(F(1), 100, (1, 100), (True, True)),
        Case(F(2), 100, (1, 100), (False, True)),
    ]
    rule, best = optimize(rows, F(1, 2))
    assert rule.actions == (0, 1) and best.saving == 0 and not best.violations
    assert not best.qualifies
    assert frontier(rows) == [(F(0), 0, 99), (F(1, 2), 0, 0), (F(1), 1, 99)]


def test_exact_single_point_and_interval_readings_keep_tie_direction():
    q = Rule((F(-1), F(1)), (0, 1, 0), (False, True))
    assert q.possible(F(0), F(1)) == (0, 1)
    assert q.possible(F(-2), F(1)) == q.possible(F(2), F(1)) == (0,)
    assert q.choose(F(1) - F(1, 10**100)) == 1
    with pytest.raises(ValueError):
        q.possible(F(0), 0.0)


def test_partial_cost_tables_and_unsupported_choices_fail_closed():
    r = Case(F(1), 2, (1,), (True,))
    with pytest.raises(ValueError):
        Case(F(0), 2, (1,), (None,))
    with pytest.raises(ValueError):
        optimize([r, Case(F(1), 2, (1, 2), (True, True))], F(0))
    with pytest.raises(ValueError):
        evaluate([r], Rule((), (1,), ()), F(0))
    with pytest.raises(ValueError):
        optimize([], F(0))
    with pytest.raises(ValueError):
        frontier([])
    with pytest.raises(ValueError):
        Rule((F(1), F(1)), (1, 2, 3), (True, True))

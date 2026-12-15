"""Independent comparisons on constructed records, with optional SciPy HiGHS."""

import json
import random
import runpy
import sys
from collections import Counter
from fractions import Fraction as Q
from itertools import combinations, pairwise, product
from pathlib import Path
from time import perf_counter

from nisayon.instrumentation.hold import _peaks, _resolution, _Sample

reference = runpy.run_path(str(Path(__file__).parents[1] / "paired-states-2026-12-15/hold.py"))[
    "peak"
]


def number(d):
    return Q(d["numerator"], d["denominator"])


def recorder_example():
    """Compare fixed schedules in milliseconds, including two shortcuts."""
    result = {}
    for step, jitter, loss in [(20, 0, 0), (20, 1, 0), (20, 1, 1), (10, 1, 1)]:
        windows = [(0, 0)] + [(t - jitter, t + jitter) for t in range(step, 80, step)]
        windows.append((80, 80))
        ns = [(a * 10**6, b * 10**6) for a, b in windows]
        audit = _resolution(ns, 80_000_000, loss, Q(1, 10**6), 2, 16, 30)
        distance = number(audit["worst_distance_ns"]) / 10**6
        width = number(audit["max_indistinguishable_peak_difference"])
        result[f"step_{step}_jitter_{jitter}_loss_{loss}"] = {
            "distance_ms": str(distance),
            "one_error_shortcut": str(2 + distance),
            "peak_difference": str(width),
            "meets_16": audit["meets_resolution"],
        }
    return result


def plan_check():
    """Enumerate losses and all endpoint assignments, including edges."""
    count = 0
    for n in range(1, 7):
        for widths in product((0, 1), repeat=n):
            windows = [(4 * i + 1, 4 * i + 1 + w) for i, w in enumerate(widths)]
            for k in range(n):
                end = 4 * n
                result = _resolution(windows, end, k, Q(3, 2), 2, 6, 30)
                witness = result["witness"]
                t = number(witness["peak_at_ns"])
                retained = [
                    win[int(i >= witness["use_window_end_from_slot"])]
                    for i, win in enumerate(windows)
                    if i not in witness["lost_slots"]
                ]
                assert len(retained) == n - k
                worst = 0
                for size in range(n - k, n + 1):
                    for keep in combinations(windows, size):
                        for times in product(*(set(w) for w in keep)):
                            gap = max(
                                [times[0], end - times[-1]]
                                + [Q(b - a, 2) for a, b in pairwise(times)]
                            )
                            worst = max(worst, gap)
                assert (
                    min(abs(t - s) for s in retained)
                    == worst
                    == number(result["worst_distance_ns"])
                )
                assert number(witness["alternative_peak"]) == 30 + 4 + Q(3, 2) * worst
                count += 1
    return count


def enumeration(rows, end, rate):
    """Try every sample-time tuple on a rational lattice, using N117 for fixed times."""
    p = max(1, rate.numerator)
    choices = [[Q(t, p) for t in range(p * s.start, p * s.end + 1)] for s in rows]
    answers = []
    for times in product(*choices):
        sample = [(t, s.lower, s.upper) for t, s in zip(times, rows, strict=True)]
        peaks = reference(sample, rate, end)
        if peaks is not None:
            answers.append(peaks)
    return (min(a for a, _ in answers), max(b for _, b in answers)) if answers else None


def linear_program(rows, end, rate, solve):
    # Each knot has time and value. Consecutive chords must respect the
    # rate. Insert a free maximum in every possible position in turn.
    def solve_at(cut):
        bounds = [((s.start, s.end), (s.lower, s.upper)) for s in rows]
        if cut is not None:
            bounds.insert(cut, ((0, end), (0, None)))
        bounds = [pair for b in bounds for pair in b]
        if cut is None:
            bounds.append((0, None))
        cost = [0] * len(bounds)
        cost[-1 if cut is None else 2 * cut + 1] = 1 if cut is None else -1
        matrix = []
        for i in range(0, len(bounds) - 3, 2):
            for sign in (-1, 0, 1):
                eq = [0] * len(bounds)
                eq[i : i + 4] = [
                    float(rate) if sign else 1,
                    sign,
                    -float(rate) if sign else -1,
                    -sign,
                ]
                matrix.append(eq)
        if cut is None:
            for i in range(1, len(bounds), 2):
                eq = [0] * len(bounds)
                eq[i], eq[-1] = 1, -1
                matrix.append(eq)
        sol = solve(cost, A_ub=matrix, b_ub=[0] * len(matrix), bounds=bounds, method="highs")
        if sol.status == 2:
            return None
        if not sol.success:
            raise RuntimeError(sol.message)
        return abs(sol.fun)

    low = solve_at(None)
    if low is None:
        return None
    highs = [solve_at(cut) for cut in range(len(rows) + 1)]
    assert None not in highs
    return low, max(highs)


def actual(rows, end, rate):
    try:
        result = _peaks(rows, end, rate)
    except ValueError as exc:
        assert "no compatible history" in str(exc)
        return None
    times = [number(result["sample_times_ns"][str(s.slot)]) for s in rows]
    assert all(s.start <= t <= s.end for t, s in zip(times, rows, strict=True))

    def upper(t):
        return min(s.upper + rate * abs(t - x) for x, s in zip(times, rows, strict=True))

    low, high = number(result["minimum"]), number(result["maximum"])
    t = number(result["peak_at_ns"])
    assert 0 <= t <= end and upper(t) == high
    for x, s in zip(times, rows, strict=True):
        assert s.lower <= min(low, upper(x)) <= upper(x) <= s.upper
    return low, high


def check(solve=None):
    stats = Counter()
    start = perf_counter()
    plans = plan_check()
    plan_s = perf_counter() - start
    # All 6 interval bands at each time, both exact and variable windows.
    bands = [(lo, hi) for lo in range(3) for hi in range(lo, 3)]
    start = perf_counter()
    for widths in product((0, 1), repeat=3):
        for rate in (Q(0), Q(1, 3), Q(1), Q(2, 3)):
            for values in product(bands, repeat=3):
                rows = [_Sample(i, 2 * i, 2 * i + widths[i], *v) for i, v in enumerate(values)]
                expected = enumeration(rows, 6, rate)
                assert actual(rows, 6, rate) == expected, (rows, rate, expected)
                stats["empty" if expected is None else "feasible"] += 1
    report = dict(plans=plans, plan_s=plan_s, exact=dict(stats), exact_s=perf_counter() - start)
    report["recorder"] = recorder_example()
    if solve is None:
        return report
    rng = random.Random(117118)
    stats = Counter()
    elapsed = 0
    direct = 0
    for j in range(256):
        n = rng.randint(1, 8)
        rate = Q(rng.randint(0, 5), rng.randint(1, 6))
        rows = []
        for i in range(n):
            y, r = rng.randint(0, 10), rng.randint(0, 3)
            rows.append(_Sample(i, 4 * i, 4 * i + rng.randint(0, 3), max(0, y - r), y + r))
        start = perf_counter()
        result = actual(rows, 4 * n, rate)
        direct += perf_counter() - start
        start = perf_counter()
        other = linear_program(rows, 4 * n, rate, solve)
        elapsed += perf_counter() - start
        assert (result is None) == (other is None), (j, result, other)
        if result is not None:
            assert max(abs(float(x) - y) for x, y in zip(result, other, strict=True)) <= 1e-8, (
                j,
                result,
                other,
            )
        stats["empty" if other is None else "feasible"] += 1
    # Deliberately resolve a fraction smaller than a binary64 increment at 1.
    rows = [_Sample(i, i, i, 1, 1) for i in (0, 1)]
    rate = Q(1, 10**18)
    exact = actual(rows, 1, rate)
    assert exact == (Q(1), 1 + rate / 2)
    report.update(
        lp=dict(stats),
        lp_s=elapsed,
        exact_with_witness_s=direct,
        boundary=dict(exact_max=str(exact[1]), lp_max=linear_program(rows, 1, rate, solve)[1]),
    )
    return report


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("run with assertions enabled")
    if sys.argv[1:] == ["--lp"]:
        from scipy.optimize import linprog

        result = check(linprog)
    elif not sys.argv[1:]:
        result = check()
    else:
        raise SystemExit("usage: check.py [--lp]")
    print(json.dumps(result, indent=2))

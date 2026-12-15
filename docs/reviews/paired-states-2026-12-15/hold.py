"""Exact arithmetic checks for HOLD.md. All inputs are constructed."""

from collections import Counter
from fractions import Fraction as Q
from itertools import pairwise, product


def peak(samples, rate=1, end=4):
    """Sorted distinct times, exact integers or fractions and start time zero."""
    assert samples and rate >= 0 and end >= 0
    assert all(0 <= t <= end and 0 <= lo <= hi for t, lo, hi in samples)
    assert all(x[0] < y[0] for x, y in pairwise(samples))

    def upper(t):
        return min(hi + rate * abs(t - s) for s, _, hi in samples)

    knots = [(t, upper(t)) for t, _, _ in samples]
    if any(lo > cap for (_, lo, _), (_, cap) in zip(samples, knots, strict=True)):
        return None
    maxima = [upper(0), upper(end)]
    for (s, left), (t, right) in pairwise(knots):
        maxima.append(Q(left + right + rate * (t - s), 2))
    return max(lo for _, lo, _ in samples), max(maxima)


def walk(samples, rate, end=4):
    """Enumerate attainable (value, peak) pairs on a half-unit lattice."""
    bands = {2 * t: (2 * lo, 2 * hi) for t, lo, hi in samples}
    states = set()
    # No cone from any one of the samples can exceed 3 + 4 on this grid.
    for tick in range(2 * end + 1):
        lo, hi = bands.get(tick, (0, 14))
        if tick == 0:
            states = {(y, y) for y in range(lo, hi + 1)}
        else:
            states = {
                (z, max(m, z))
                for y, m in states
                for z in range(max(lo, y - rate), min(hi, y + rate) + 1)
            }
    if not states:
        return None
    peaks = [Q(m, 2) for _, m in states]
    return min(peaks), max(peaks)


def check():
    examples = [
        ([], (0, 2)),
        ([(2, 0, Q(1, 10))], (0, Q(21, 20))),
        ([(2, 0, 0)], (0, 1)),
        ([(2, Q(11, 10), Q(6, 5))], (Q(11, 10), Q(8, 5))),
        ([(2, 3, 3)], None),
    ]
    for extra, expected in examples:
        assert peak([(0, 0, 0), *extra, (4, 0, 0)]) == expected
    assert peak([(0, 0, 0), (3, 0, 0), (6, 0, 0)], end=6) == (0, Q(3, 2))
    counts = Counter()
    bands = [(lo, hi) for lo in range(4) for hi in range(lo, 4)]
    for times in [(0, 2, 4), (0, 1, 4), (1, 3), (2,)]:
        for rate in (0, 1):
            for intervals in product(bands, repeat=len(times)):
                samples = [(t, *band) for t, band in zip(times, intervals, strict=True)]
                result = peak(samples, rate)
                assert result == walk(samples, rate), samples
                if result is None:
                    counts["invalid"] += 1
                elif result[1] <= 1:
                    counts["supported"] += 1
                elif result[0] > 1:
                    counts["violated"] += 1
                else:
                    counts["unresolved"] += 1
    print(sum(counts.values()), dict(sorted(counts.items())))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("run with assertions enabled")
    check()

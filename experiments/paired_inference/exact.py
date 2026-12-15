"""Fixed paired score tests. Error certificates use only integer arithmetic."""

from __future__ import annotations

from fractions import Fraction
from functools import cache
from math import ceil, comb

import numpy as np
from scipy.stats import binom, norm


def accepts(n, m, k, critical, direction):
    """Compare a constrained score to critical/100, without a square root.

    K gains, m-K losses, n-m ties. Under difference -1/20 the constrained
    MLE of discordance is (b+sqrt(d))/(40n). Check the sign before squaring.
    """
    s = 2 * k - m
    offset = 20 * s + n
    if direction * offset <= 0:
        return False
    b = 20 * m - s
    d = b * b + 4 * n * (20 * s + n - m)
    lhs = 10000 * offset**2 - critical**2 * (10 * b - n)
    return lhs > 0 and lhs**2 > 100 * critical**4 * d


def limits(n, critical, direction):
    # Exact enumeration also verifies monotonicity for the composite null.
    cuts = []
    for m in range(n + 1):
        values = [accepts(n, m, k, critical, direction) for k in range(m + 1)]
        num = sum(values)
        threshold = m + 1 - num if direction == 1 else num
        if values != ([direction == -1] * threshold + [direction == 1] * (m + 1 - threshold)):
            raise ArithmeticError("non-monotonicity in gains")
        cuts.append(threshold)
    if direction == -1:
        # For q < .05, all losses is least favorable. Its reject event
        # increases with m, hence is dominated by q=.05 with no gains.
        all_losses = [k > 0 for k in cuts]
        if all_losses != sorted(all_losses):
            raise ArithmeticError("non-monotonicity below the boundary")
    return cuts


def coefficients(cuts, direction):
    """Boundary risks conditional on j high-discordance mixture labels.

    All numerators share denominator 40**n. A low label contributes a
    loss with probability 2/40, else a tie. A high one always differs and
    gives a gain with probability 19/40. Conditional on j, the two counts
    are independent binomials. Only row storage is needed.
    """
    n = len(cuts) - 1
    risks = []
    for j in range(n + 1):
        # Binomial right-tail numerators Pr(K >= b | j).
        tail = [0] * (n + 2)
        mass = 19**j
        for b in range(j, -1, -1):
            tail[b] = tail[b + 1] + mass
            if b:
                mass = mass * b * 21 // ((j - b + 1) * 19)
        weight = 38 ** (n - j)
        numerator = 0
        for h in range(n - j + 1):
            numerator += weight * tail[cuts[j + h]]
            if h < n - j:
                weight = weight * (n - j - h) // (19 * (h + 1))
        risks.append(numerator if direction == 1 else 40**n - numerator)
    return risks


SCALE = 10**14


def supremum(risks, denominator):
    """Enclose the maximum of a Bernstein polynomial on the entire unit interval.

    Subdivision at 1/2 is exact in real arithmetic. Round the lower coefficients
    down and the upper ones up at every average. Bounds in the queue enclose
    all subintervals, including their endpoints. No floating-point pruning.
    """
    low = np.array([x * SCALE // denominator for x in risks], dtype=np.int64)
    high = low + 1
    lower = int(max(low[0], low[-1]))
    queue = [(int(high.max()), low, high)]
    for _ in range(4096):
        queue.sort(key=lambda t: t[0])
        upper, lo, hi = queue.pop()
        if (upper - lower) * 10**8 <= SCALE:
            return dict(lower=lower, upper=upper, scale=SCALE)
        left = []
        right = []
        while True:
            left.append((lo[0], hi[0]))
            right.append((lo[-1], hi[-1]))
            if len(lo) == 1:
                break
            lo = (lo[1:] + lo[:-1]) // 2
            hi = (hi[1:] + hi[:-1] + 1) // 2
        lower = max(lower, int(lo[0]))
        for child in (left, right[::-1]):
            a, b = np.array(child, dtype=np.int64).T
            queue.append((int(b.max()), a, b))
    raise ArithmeticError("supremum width target not reached")


@cache
def paired(n, alpha, direction):
    if direction not in (-1, 1) or not isinstance(alpha, Fraction):
        raise ValueError("signed route and rational budget required")
    critical = (
        170
        if (n, alpha, direction) == (300, Fraction(1, 20), 1)
        else ceil(100 * norm.isf(float(alpha)))
    )
    den = 40**n
    while critical <= 500:
        cuts = limits(n, critical, direction)
        risks = coefficients(cuts, direction)
        mass = max(risks)
        if mass * alpha.denominator <= alpha.numerator * den:
            return np.array(cuts), dict(
                cutoff_hundredths=critical,
                spend=str(alpha),
                max_coefficient_numerator=str(mass),
                denominator=str(den),
                upper=float(Fraction(mass, den)),
                supremum=supremum(risks, den) if n == 300 else None,
            )
        if (n, alpha, direction) == (300, Fraction(1, 20), 1):
            raise ArithmeticError("exposed threshold failed")
        critical += 1
    raise ArithmeticError("no valid threshold")


def target(n, alpha, direction):
    """Most inclusive binomial tail within spend. Empty tails are allowed."""
    num = 0
    for k in range(n, -1, -1) if direction == 1 else range(n + 1):
        num += comb(n, k) * 9**k
        if num * alpha.denominator > alpha.numerator * 10**n:
            return k + direction
    raise ArithmeticError("invalid spend")


def marginal(n, cuts, q, gap):
    m = np.arange(n + 1)
    return float(binom.pmf(m, n, q) @ binom.sf(cuts - 1, m, (q + gap) / (2 * q)))


def planning(n):
    alpha = Fraction(1, 20)
    positive, cert = paired(n, alpha, 1)
    goal = target(n, alpha, 1)
    p = float(binom.sf(goal - 1, n, 0.97))
    values = {}
    for q in (6, 12, 18):
        r = marginal(n, positive, q / 100, 0)
        values[str(q)] = dict(
            boundary=marginal(n, positive, q / 100, -0.05),
            one=r,
            three_independent=r**3,
            overall_lower=max(0.0, p - 3 * (1 - r) - 0.01),
        )
    return dict(n=n, certificate=cert, absolute_threshold=goal, absolute_power=p, percent=values)

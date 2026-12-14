"""Exact feasibility of closed disks by a minimum enclosing power ball.

For disk i, p_i(z) = |z-c_i|² - r_i². Their intersection is nonempty iff
min_z max_i p_i(z) <= 0. At the minimizer, the active gradients contain
zero in their convex hull. In the plane at most three suffice. Return
their positive barycentric weights so the caller can check optimality
without running the search.
"""

from fractions import Fraction
from itertools import combinations
from math import lcm
from typing import NamedTuple


class Disk(NamedTuple):
    x: int
    y: int
    radius: int


def _weights(a: Disk, b: Disk | None = None, c: Disk | None = None):
    """Solve for a point in the affine hull with equal power on this support."""
    if b is None:
        return (Fraction(1),)
    ux, uy = b.x - a.x, b.y - a.y
    uu = ux * ux + uy * uy
    if not uu:
        return ()
    right = uu + a.radius**2 - b.radius**2
    if c is None:
        t = Fraction(right, 2 * uu)
        return (1 - t, t)
    vx, vy = c.x - a.x, c.y - a.y
    vv, uv = vx * vx + vy * vy, ux * vx + uy * vy
    det = uu * vv - uv * uv
    if not det:
        return ()  # A collinear support reduces to a pair or a singleton.
    other = vv + a.radius**2 - c.radius**2
    t = Fraction(vv * right - uv * other, 2 * det)
    s = Fraction(uu * other - uv * right, 2 * det)
    return (1 - t - s, t, s)


def _farthest(disks, weights, indices):
    """Compare powers as integers by clearing the center's denominator."""
    den = lcm(*(w.denominator for w in weights.values()))
    x = sum(int(w * den) * disks[i].x for i, w in weights.items())
    y = sum(int(w * den) * disks[i].y for i, w in weights.items())

    def power(i):
        d = disks[i]
        return (x - den * d.x) ** 2 + (y - den * d.y) ** 2 - (den * d.radius) ** 2

    far = max(indices, key=power)
    return far if power(far) > power(next(iter(weights))) else None


def minimum_power_support(disks: list[Disk]) -> dict[int, Fraction]:
    """Pivot only on a strict violation. Every pivot increases the exact minimum.

    The old support has a unique minimizer, which the new disk excludes at
    its current level. The optimum on the support plus this disk must use
    the new constraint. There are finitely many possible support levels.
    No floating epsilon, iteration cutoff or general-purpose optimizer.
    """
    if not disks:
        raise ValueError("at least one disk required")
    support = {0: Fraction(1)}
    while (far := _farthest(disks, support, range(len(disks)))) is not None:
        active = (*support, far)
        for size in range(3):
            for subset in combinations(support, size):
                basis = (far, *subset)
                weights = _weights(*(disks[i] for i in basis))
                if not weights or min(weights) <= 0:
                    continue
                candidate = dict(zip(basis, weights, strict=True))
                if _farthest(disks, candidate, active) is None:
                    support = candidate
                    break
            else:
                continue
            break
        else:
            raise ArithmeticError("no valid basis for the pivot")
    return support

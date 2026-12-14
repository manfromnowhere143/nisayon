"""Worst-case service dispatch from one bounded height reading.

A command's closed interval lists the true target heights it can serve
on *every* required reset. Inputs are integer micrometres. Calculations
are exact, including a shared endpoint. No distributional assumption.
"""

from __future__ import annotations

from fractions import Fraction

from .contact_rules import integer, require


def _ranges(actions, domain):
    lower, upper = domain
    for endpoint in domain:
        integer(endpoint, -(10**9), 10**9)
    require(
        lower <= upper and isinstance(actions, dict) and len(actions) <= 128,
        "invalid service domain",
    )
    for key, (a, b) in actions.items():
        require(type(key) is str and key, "missing command identity")
        integer(a, -(10**9), 10**9)
        integer(b, -(10**9), 10**9)
        require(a <= b, "empty command range")
        if b >= lower and a <= upper:
            yield max(lower, a), min(upper, b), key


def dispatch(actions, domain, *, error_um):
    """Return a policy or a common reading witnessing failure.

    Doubled coordinates represent half micrometres. One reading y must
    select an action covering [y-E,y+E] clipped to the target domain.
    Without a reading, only a single action covering the whole domain works.
    """
    ranges = list(_ranges(actions, domain))
    lo, hi = domain
    if error_um is None:
        choices = sorted(k for a, b, k in ranges if (a, b) == (lo, hi))
        return {"covered": bool(choices), "constant": choices[0] if choices else None}
    require(type(error_um) in (int, Fraction) and error_um >= 0, "invalid error bound")
    twice = Fraction(error_um) * 2
    require(twice.denominator == 1, "use half micrometres")
    e = int(twice)
    left, right = 2 * lo - e, 2 * hi + e
    valid = []
    for a, b, k in ranges:
        begin = left if a == lo else 2 * a + e
        end = right if b == hi else 2 * b - e
        if begin <= end:
            valid.append((begin, end, k))
    # Greedy union of closed intervals. Sorted order also fixes tie breaking.
    policy = []
    until = left
    for begin, end, key in sorted(valid):
        if begin > until:
            # Twice the midpoint in doubled coordinates. Use quarter units.
            return {"covered": False, "witness_quarter_um": until + begin}
        if not policy or end > until:
            policy.append({"command": key, "through_half_um": end})
            until = end
        if until == right:
            return {"covered": True, "from_half_um": left, "policy": policy}
    return {"covered": False, "witness_quarter_um": right * 2}


def choose(certificate, reading_um):
    """Apply a proved policy using only the reading. Refuse unmodeled observations."""
    require(certificate["covered"], "no policy under this uncertainty")
    if "constant" in certificate:
        return certificate["constant"]
    require(type(reading_um) in (int, Fraction), "reading must be exact")
    y = 2 * reading_um
    require(y >= certificate["from_half_um"], "observation below domain")
    for bound in certificate["policy"]:
        if y <= bound["through_half_um"]:
            return bound["command"]
    raise ValueError("observation above domain")


def radius(actions, domain):
    """Largest continuous error radius. Interior edges have slopes +1 or -1.

    Endpoints are integers, so any first loss occurs at a half-integer.
    Closed intervals still meet at that value. Once 2E spans the domain,
    its midpoint requires a single action serving the whole domain.
    """
    if dispatch(actions, domain, error_um=None)["covered"]:
        return {"status": "no_reading_required"}
    if not dispatch(actions, domain, error_um=0)["covered"]:
        return {"status": "unserved_with_exact_height"}
    a, b = 0, domain[1] - domain[0]
    while b - a > 1:
        middle = (a + b) // 2
        if dispatch(actions, domain, error_um=Fraction(middle, 2))["covered"]:
            a = middle
        else:
            b = middle
    return {
        "status": "finite",
        "radius_half_um": a,
        "limit": dispatch(actions, domain, error_um=Fraction(a, 2)),
        "above": dispatch(actions, domain, error_um=Fraction(b, 2)),
    }


def dispatch_with_margin(actions, domain, *, error_um):
    """Maximize common inward movement of command limits at a fixed reading error.

    Doubling the original micrometre grid makes half-unit bounds integral.
    The returned policy consumes readings in the original units. A margin
    only protects interval motion, never a loss of a required trajectory.
    """
    base = dispatch(actions, domain, error_um=error_um)
    if not base["covered"]:
        return {"policy": base, "margin_half_um": None}
    require(
        all(abs(v) <= 500_000_000 for pair in [domain, *actions.values()] for v in pair),
        "margin calculation needs room to double the domain",
    )

    def policy(shrink):
        reduced = {
            key: (2 * a + shrink, 2 * b - shrink)
            for key, (a, b) in actions.items()
            if b - a >= shrink
        }
        return dispatch(
            reduced, [2 * x for x in domain], error_um=None if error_um is None else 2 * error_um
        )

    low, high = 0, 1 + max(b - a for a, b in actions.values())
    while high > low + 1:
        middle = (high + low) // 2
        if policy(middle)["covered"]:
            low = middle
        else:
            high = middle
    best = policy(low)
    if error_um is not None:
        best["from_half_um"] //= 2
        for branch in best["policy"]:
            branch["through_half_um"] //= 2
    return {"policy": best, "margin_half_um": low}

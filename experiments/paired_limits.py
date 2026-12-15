"""Power limits for N116. Offline arithmetic only, no candidate or deployment decisions."""

from __future__ import annotations

import gzip
import json
from fractions import Fraction
from hashlib import sha256
from math import ceil, comb, floor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVIEWS = ROOT / "docs/reviews"
PRIOR = REVIEWS / "paired-2026-12-15"
OUTPUT = REVIEWS / "paired-limits-2026-12-15/bounds.json"
PINS = {
    PRIOR / "protocol.json": "e593688a580046376328061e99e738d5502d1859c1ffb28d97fa154db524906b",
    PRIOR / "paths.json": "ffb615ef77eca096dc5e177b3206cc99f943763b47103bf7871aee170fba493a",
    ROOT / "experiments/paired_inference/exact.py": (
        "d4117ab97685ceb59a97932767a259ac1bd5dd8f3b6859e00ab6e460da2e193d"
    ),
}
ALPHA = Fraction(1, 20)
ALARM = Fraction(1, 100)
SCALE = 10**9
BINS = 1024
MASS_SCALE = 10**16


def masses(n, q, gap):
    """Trinomial numerators over 2000**n in (discordances, gains) order.

    q and gap are integer thousandths. Only interior witnesses are needed.
    """
    if any(type(x) is not int for x in (n, q, gap)) or n < 1 or not abs(gap) < q < 1000:
        raise ValueError("expected positive horizon and interior integer probabilities")
    gain, loss, tie = q + gap, q - gap, 2000 - 2 * q
    row = tie**n
    for m in range(n + 1):
        weight = row
        for k in range(m + 1):
            yield weight
            weight = weight * (m - k) * gain // ((k + 1) * loss)
        row = row * (n - m) * loss // ((m + 1) * tie)


def single(n, q, q0, multiplier, *, gap=0, alpha=ALPHA):
    """Bound one changed channel, including the case of three identical copies."""
    if type(multiplier) is not int or multiplier <= 0 or not 0 < alpha < 1:
        raise ValueError("positive multiplier and valid error budget required")
    lam = Fraction(multiplier, 100)
    cells = zip(masses(n, q, gap), masses(n, q0, -50), strict=True)
    residual = sum(max(0, lam.denominator * p - lam.numerator * r) for p, r in cells)
    return alpha * lam + Fraction(residual, lam.denominator * 2000**n)


def hinge_cube(weights):
    """Sum w[i] w[j] w[k] (B-i-j-k)_+ using two prefix sums for the last index."""
    bins = len(weights)
    partial = [0]
    total = 0
    for w in weights:
        total += w
        partial.append(partial[-1] + total)
    return sum(
        a * b * partial[bins - i - j]
        for i, a in enumerate(weights)
        for j, b in enumerate(weights[: bins - i])
    )


def joint(n, q, q0, multiplier, bins=BINS):
    """A valid size-.05 rule must control each of three whole-experiment nulls.

    Bound E_P[(1 - X1 - X2 - X3)_+], X_i = lambda Q_i/(3P).
    Convex interpolation and upward mass rounding both enlarge the bound.
    """
    if type(multiplier) is not int or multiplier <= 0 or type(bins) is not int or bins < 1:
        raise ValueError("positive integer multiplier and grid size required")
    weights = [0] * (bins + 1)
    for p, r in zip(masses(n, q, 0), masses(n, q0, -50), strict=True):
        # Bin coordinates are B * (multiplier/100) * r / (3*p).
        scaled = bins * multiplier * r
        if scaled >= bins * 300 * p:
            continue  # Any single X_i >= 1 forces the hinge to zero.
        left, remainder = divmod(scaled, 300 * p)
        weights[left] += 300 * p - remainder
        weights[left + 1] += remainder
    # At index B the hinge is also zero. Keep the original denominator.
    den = 300 * 2000**n
    upper = [(w * MASS_SCALE + den - 1) // den for w in weights[:-1]]
    return ALPHA * Fraction(multiplier, 100) + Fraction(hinge_cube(upper), bins * MASS_SCALE**3)


def binary_tail(n, success, threshold, positive):
    selected = range(threshold, n + 1) if positive else range(threshold + 1)
    numerator = sum(comb(n, k) * success**k * (100 - success) ** (n - k) for k in selected)
    return Fraction(numerator, 100**n)


def paired_tail(cuts, q, gap, positive):
    n = len(cuts) - 1
    cells = masses(n, q, gap)
    selected = ((k >= cut) == positive for m, cut in enumerate(cuts) for k in range(m + 1))
    return Fraction(sum(w for w, take in zip(cells, selected, strict=True) if take), 2000**n)


def construction(n, critical, qs, veto=None):
    """One fixed look. Reuse N116's integer score ordering and all-null certificate."""
    from experiments.paired_inference.exact import coefficients, limits, target

    def certify(c, sign, budget):
        cuts = limits(n, c, sign)
        bound = Fraction(max(coefficients(cuts, sign)), 40**n)
        threshold = target(n, budget, sign)
        size = binary_tail(n, 90, threshold, sign == 1)
        if max(size, bound) > budget:
            raise ArithmeticError("unqualified endpoint")
        return cuts, dict(
            critical_hundredths=c,
            paired_size_upper=ceil(SCALE * bound),
            target_threshold=threshold,
            target_size_upper=ceil(SCALE * size),
        )

    pos, up = certify(critical, 1, ALPHA)
    target_power = binary_tail(n, 97, up["target_threshold"], True)
    good = {}
    for q in qs:
        power = paired_tail(pos, q, 0, True)
        good[str(q)] = floor(SCALE * (target_power - 3 * (1 - power) - ALARM))
    result = dict(n=n, positive=up, good_lower=good)
    if veto is not None:
        neg, down = certify(veto, -1, ALPHA / 4)
        if up["target_threshold"] <= down["target_threshold"] or any(
            a < b for a, b in zip(pos, neg, strict=True)
        ):
            raise ArithmeticError("overlapping decisions")
        absolute = binary_tail(n, 80, down["target_threshold"], False)
        retained = paired_tail(neg, 120, -100, False)
        result.update(
            negative=down,
            target_harm_lower=floor(SCALE * (absolute - ALARM)),
            retained_harm_lower=floor(SCALE * (retained - ALARM)),
        )
    return result


def check_archive(protocol):
    archive = REVIEWS / "verification-2026-12-15/development/rows.jsonl.gz"
    raw = archive.read_bytes()
    if sha256(raw).hexdigest() != protocol["n115_data_sha256"]:
        raise ValueError("development archive changed")
    heights = [json.loads(line)["heights"] for line in gzip.decompress(raw).splitlines()]
    if len(heights) != 2040 or any(len(h) != 80 for h in heights):
        raise ValueError("wrong development frame")
    final = sum(h[-1] > 0.84 for h in heights)
    held = sum(min(h[-5:]) > 0.84 for h in heights)
    return dict(runs=len(heights), final=final, held=held, final_without_hold=final - held)


def report():
    for path, digest in PINS.items():
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"changed input: {path.name}")
    protocol = json.loads((PRIOR / "protocol.json").read_bytes())
    trials = json.loads((PRIOR / "paths.json").read_bytes())["rows"]
    observed = {r["name"]: r["results"]["fixed"]["accept"] for r in trials}
    # (good q, null q, lambda in hundredths). These are witnesses, not optima.
    at_cap = []
    for q, q0, lam in [(60, 82, 234), (120, 133, 418), (180, 189, 407)]:
        invalid = Fraction(3, 100) * Fraction(q, 2000)
        at_cap.append(
            dict(
                q=q,
                q0=q0,
                lambda_hundredths=lam,
                power_upper=ceil(SCALE * joint(300, q, q0, lam)),
                fixed_accepts_of_100000=observed[f"equal-{q // 10}"],
                at_least_one_impossible_pair_lower=floor(SCALE * (1 - (1 - invalid) ** 300)),
            )
        )
    excluded = [
        dict(n=n, q=q, q0=q0, lambda_hundredths=lam, power_upper=ceil(SCALE * joint(n, q, q0, lam)))
        for n, q, q0, lam in [(246, 60, 83, 335), (453, 120, 133, 313), (667, 180, 188, 309)]
    ]
    # Only for a local veto looking at the damaged stream, and three other
    # local vetoes whose inputs have unchanged laws under the boundary.
    harm = single(300, 120, 90, 1054, gap=-100, alpha=ALPHA / 4)
    return dict(
        status="analytical development only",
        probability_scale=SCALE,
        q_units="thousandths",
        bins=BINS,
        mass_scale=MASS_SCALE,
        n115=check_archive(protocol),
        independent_at_300=at_cap,
        excluded_through=excluded,
        shared_12_at_300=dict(
            q=120,
            q0=136,
            lambda_hundredths=290,
            power_upper=ceil(SCALE * single(300, 120, 136, 290)),
            fixed_accepts_of_100000=observed["equal-shared"],
        ),
        local_veto_at_300=dict(
            q=120,
            gap=-100,
            q0=90,
            lambda_hundredths=1054,
            damaged_route_upper=ceil(SCALE * harm),
            any_local_veto_upper=ceil(SCALE * (harm + 3 * ALPHA / 4)),
        ),
        constructions=[
            construction(290, 169, [60]),
            construction(520, 168, [120]),
            construction(750, 168, [60, 120, 180], veto=233),
        ],
    )


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True))

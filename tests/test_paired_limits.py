"""Check the paired power bounds without relying on statistical simulations."""

import json
from fractions import Fraction
from itertools import product
from math import ceil, comb, prod

import pytest

from experiments import paired_limits as limits


def test_direct_enumeration_of_ordered_pairs_and_whole_path_nulls():
    # One complete path has two ordered signs. Select which stream is
    # damaged once for the whole path, never once per reset.
    def ordered(law):
        return [prod(path) for path in product(law, repeat=2)]

    good = ordered([120, 120, 1760])
    bad = ordered([83, 183, 1734])
    cells = list(zip(good, bad, strict=True))
    assert sum(good) == sum(bad) == 2000**2
    assert sum(limits.masses(12, 120, -100)) == 2000**12
    for multiplier in (5, 100, 150, 418):
        lam = Fraction(multiplier, 100)
        residual = sum(
            max(0, a * b * c - lam * (x * b * c + a * y * c + a * b * z) / 3)
            for (a, x), (b, y), (c, z) in product(cells, repeat=3)
        )
        exact = lam / 20 + residual / Fraction(2000**6)
        bound = limits.joint(2, 120, 133, multiplier, bins=64)
        assert exact <= bound <= exact + Fraction(3, 64)
        direct = sum(max(0, a - lam * x) for a, x in cells)
        assert limits.single(2, 120, 133, multiplier) == lam / 20 + direct / Fraction(2000**2)


def test_hinge_includes_zero_discards_exact_boundary_and_counts_permutations():
    weights = [10, 7, 3, 2, 1]
    assert limits.hinge_cube(weights) == sum(
        weights[a] * weights[b] * weights[c] * max(0, 5 - a - b - c)
        for a, b, c in product(range(5), repeat=3)
    )


def _rounded_upper(n, q, q0, lam):
    """Independent bound. Round ratios down, then cube a polynomial exactly.

    Use binomial coefficients and base-100 good probabilities. Each
    coefficient of the cube fits in a digit by the sum-of-masses bound.
    """
    assert q % 20 == 0
    bins = 16384
    gains, losses, ties = [[x**i for i in range(n + 1)] for x in (q0 - 50, q0 + 50, 2000 - 2 * q0)]
    hist = [0] * bins
    for m in range(n + 1):
        atom = (q // 20) ** m * (100 - q // 10) ** (n - m)
        denominator = 300 * atom * 20**n
        multiplicity = comb(n, m)
        for k in range(m + 1):
            r = gains[k] * losses[m - k] * ties[n - m]
            index = bins * lam * r // denominator
            if index < bins:
                hist[index] += atom * multiplicity * comb(m, k)
    unit = 10**15
    hist = [ceil(Fraction(x * unit, 100**n)) for x in hist]
    width = (sum(hist) ** 3).bit_length() // 8 + 1
    packed = int.from_bytes(b"".join(x.to_bytes(width, "little") for x in hist), "little")
    cube = (packed**3).to_bytes(width * bins * 3, "little")
    total = sum(
        (bins - j) * int.from_bytes(cube[j * width : (j + 1) * width], "little")
        for j in range(bins)
    )
    return Fraction(lam, 2000) + Fraction(total, bins * unit**3)


def test_second_calculation_also_excludes_the_reported_horizons():
    data = json.loads(limits.OUTPUT.read_text())
    for row in data["independent_at_300"] + data["excluded_through"]:
        other = _rounded_upper(row.get("n", 300), row["q"], row["q0"], row["lambda_hundredths"])
        assert abs(other - Fraction(row["power_upper"], 10**9)) < Fraction(2, 10000)
        if row["power_upper"] < 800000000:
            assert other < Fraction(4, 5)


def test_compatible_target_kernel_preserves_the_likelihood_ratio():
    data = json.loads(limits.OUTPUT.read_text())
    witnesses = data["independent_at_300"] + data["excluded_through"] + [data["shared_12_at_300"]]
    for row in witnesses:
        q, q0 = row["q"], row["q0"]
        # held gain -> (ref,candidate) = (0,1), tie -> (1,1), loss -> (1,0)
        # Fail the target only on a held loss, with this same conditional
        # probability in both worlds. All probabilities are exact.
        failure = Fraction(60, q)
        assert 0 < failure <= 1
        assert Fraction(q, 2000) * failure == Fraction(3, 100)
        assert Fraction(q0 + 50, 2000) * failure < Fraction(1, 10)
        for g, b, target_failure in [
            (q, q0 - 50, 0),
            (2000 - 2 * q, 2000 - 2 * q0, 0),
            (q, q0 + 50, failure),
        ]:
            for f in (target_failure, 1 - target_failure):
                if f:
                    assert Fraction(b * f, g * f) == Fraction(b, g)


def test_refuse_unqualified_families_and_changed_sources(monkeypatch, tmp_path):
    with pytest.raises(ValueError):
        limits.joint(300, 120, 49, 418)
    with pytest.raises(ValueError):
        limits.single(300, 120, 133, -1)
    path = tmp_path / "protocol.json"
    path.write_text("{}")
    monkeypatch.setattr(limits, "PINS", {path: "0" * 64})
    with pytest.raises(ValueError, match="changed input"):
        limits.report()
    pytest.importorskip("scipy")
    with pytest.raises(ArithmeticError, match="unqualified endpoint"):
        limits.construction(30, 20, [120])


def test_reproduce_and_check_each_direction():
    pytest.importorskip("scipy")
    data = limits.report()
    assert data == json.loads(limits.OUTPUT.read_text())
    assert data["n115"] == dict(runs=2040, final=1244, held=1239, final_without_hold=5)
    assert [r["n"] + 1 for r in data["excluded_through"]] == [247, 454, 668]
    assert all(r["power_upper"] < 800000000 for r in data["excluded_through"])
    assert data["shared_12_at_300"]["power_upper"] < 800000000
    assert data["local_veto_at_300"]["any_local_veto_upper"] < 800000000
    for example in data["constructions"]:
        assert min(example["good_lower"].values()) >= 800000000
        assert example["positive"]["paired_size_upper"] <= 50000000
    both = data["constructions"][-1]
    assert both["negative"]["paired_size_upper"] <= 12500000
    assert min(both["target_harm_lower"], both["retained_harm_lower"]) >= 800000000


def test_witnesses_respect_the_actual_height_predicates():
    from nisayon.verification.frame import score

    def realize(final, early, high, held):
        # These are values for testing the scorer, with no claim of dynamics.
        y = [0.80] * 80
        if early:
            y[49] = 0.85
        if high:
            y[50] = 0.87
        if held:
            y[-5:] = [0.85] * 5
        if final:
            y[-1] = 0.85
        assert score({"heights": y}) == [final, early, high, held]

    for signs in product((-1, 0, 1), repeat=3):
        realize(1, *(int(s <= 0) for s in signs))
        for final in (0, 1):
            if final or signs[-1] == -1:
                realize(final, *(int(s >= 0) for s in signs))

    # A different final threshold breaks this implication.
    assert score({"heights": [0.845] * 80}, 0.85) == [0, 1, 0, 1]


def test_constructive_counts_against_conditional_binomials():
    scipy = pytest.importorskip("scipy.stats")
    from experiments.paired_inference.exact import limits as score_limits

    for row in json.loads(limits.OUTPUT.read_text())["constructions"]:
        n = row["n"]
        pos = row["positive"]
        target = scipy.binom.sf(pos["target_threshold"] - 1, n, 0.97)
        cuts = score_limits(n, pos["critical_hundredths"], 1)
        for q, lower in row["good_lower"].items():
            marginal = scipy.binom.pmf(range(n + 1), n, int(q) / 1000) @ scipy.binom.sf(
                [k - 1 for k in cuts], range(n + 1), 0.5
            )
            assert 0 <= target - 3 * (1 - marginal) - 0.01 - lower / 10**9 < 1e-9
        if "negative" in row:
            neg = row["negative"]
            cuts = score_limits(n, neg["critical_hundredths"], -1)
            retained = scipy.binom.pmf(range(n + 1), n, 0.12) @ scipy.binom.cdf(
                [k - 1 for k in cuts], range(n + 1), 1 / 12
            )
            absolute = scipy.binom.cdf(neg["target_threshold"], n, 0.8)
            assert 0 <= retained - 0.01 - row["retained_harm_lower"] / 10**9 < 1e-9
            assert 0 <= absolute - 0.01 - row["target_harm_lower"] / 10**9 < 1e-9

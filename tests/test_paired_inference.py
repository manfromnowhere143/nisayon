"""N116 audit checks. The analytical tests use the locked simulation profile."""

from fractions import Fraction
from math import comb

import pytest

from experiments.paired_inference.evidence import HERE, reconstruct
from nisayon.engine.io import decode_json, file_digest


def test_forward_changes_are_recovered_from_the_poststep_rows():
    evidence = reconstruct()
    assert evidence["high"] == 12 and evidence["finite_accept"] == 5
    assert evidence["high_and_pass"] == 3 and evidence["unavoidable_high"] == 9
    assert evidence["lower_than_random"] == 34
    assert evidence == decode_json((HERE / "forward.json").read_bytes())


def test_table_pins_and_disclosed_counterexamples():
    decision = decode_json((HERE / "decision.json").read_bytes())
    for name, pin in decision["table_sha256"].items():
        assert file_digest(HERE / (name + ".json")) == pin
    assert file_digest(HERE / "protocol.json") == decision["protocol_sha256"]
    prior = decode_json((HERE / "preflight.json").read_bytes())["discordance_percent"]["18"]
    assert round(prior["plug_in_wald"]["boundary"] * 100, 2) == 5.39
    assert round(prior["usual_score"]["boundary"] * 100, 2) == 5.05
    rows = decode_json((HERE / "paths.json").read_bytes())["rows"]
    for row in rows:
        for arm in row["results"].values():
            assert sum(arm["stops"]) == arm["accept"] + arm["reject"] + arm["unresolved"] == 100000
            assert sum(i * x for i, x in enumerate(arm["stops"], 1)) == arm["pairs"]
            assert arm["complete_cost_per_correct"] is None
        assert row["results"]["fixed"]["raw_disagreement"] == 0
    assert rows[-1]["mode"] == "unblocked" and rows[-1]["monitor_gate"] is None
    assert rows[-1]["results"]["betting"]["accept"] == 30684
    assert decision["reserve"] == "closed"


@pytest.mark.parametrize("direction", [-1, 1])
def test_polynomial_against_direct_trinomial_law(direction):
    pytest.importorskip("scipy")
    from experiments.paired_inference.exact import coefficients, limits

    n = 12
    cuts = limits(n, 130, direction)
    coefficients_at_j = coefficients(cuts, direction)
    for q in (Fraction(1, 20), Fraction(3, 50), Fraction(3, 25), Fraction(7, 10), Fraction(1)):
        t = (20 * q - 1) / 19
        mix = sum(
            Fraction(num, 40**n) * comb(n, j) * t**j * (1 - t) ** (n - j)
            for j, num in enumerate(coefficients_at_j)
        )
        direct = sum(
            comb(n, m)
            * comb(m, k)
            * ((q - Fraction(1, 20)) / 2) ** k
            * ((q + Fraction(1, 20)) / 2) ** (m - k)
            * (1 - q) ** (n - m)
            for m in range(n + 1)
            for k in range(m + 1)
            if (k >= cuts[m]) == (direction == 1)
        )
        assert mix == direct


def test_intermediate_extremum_and_original_upper():
    pytest.importorskip("scipy")
    from experiments.paired_inference.exact import paired, supremum
    from experiments.paired_inference.preflight import thresholds, uniform_bound

    # 2x(1-x) peaks at 1/2. Neither a vertex nor the largest coefficient gives the maximum.
    for nums, den, expected in [([0, 1, 0], 1, Fraction(1, 2)), ([0, 2, 1], 2, Fraction(2, 3))]:
        c = supremum(nums, den)
        assert c["lower"] <= expected * c["scale"] <= c["upper"]
    t, certificate = paired(300, Fraction(1, 20), 1)
    assert thresholds() == list(t)
    old = uniform_bound(list(map(int, t)))
    assert Fraction(old["exact"]) == Fraction(
        int(certificate["max_coefficient_numerator"]), 40**300
    )
    s = certificate["supremum"]
    assert 0 < s["lower"] <= s["upper"] < 0.046 * s["scale"]
    assert (s["upper"] - s["lower"]) * 10**8 <= s["scale"]


def test_exact_permutation_limits_hold_at_every_count():
    pytest.importorskip("scipy")
    from experiments.paired_inference.rules import LOOKS, monitor

    for n in LOOKS:
        splits, runs = monitor(n)
        for k in range(1, n):
            mass = sum(
                comb(n // 2, x) * comb(n // 2, k - x)
                for x in range(k + 1)
                if abs(2 * x - k) >= splits[k]
            )
            assert 2400 * mass <= comb(n, k)
            # Enumerate run lengths as positive compositions starting with either bit.
            mass = 0
            for count in range(2, runs[k] + 1):
                for first in range(2):
                    a = (count + first) // 2
                    mass += comb(k - 1, a - 1) * comb(n - k - 1, count - a - 1)
            assert 2400 * mass <= comb(n, k)


def test_fixed_stops_match_every_terminal_completion():
    pytest.importorskip("scipy")
    from experiments.paired_inference.rules import CAP, FIXED, possible, routes

    goals, pairs = possible()[CAP - 10]
    up, down, positive, negative, _ = routes(CAP, FIXED[CAP])
    for c in range(CAP - 9):
        expected = {1 if c + i >= up else 2 if c + i <= down else 4 for i in range(11)}
        assert goals[c] == sum(expected)
    for m in range(0, 291, 13):
        for k in range(m + 1):
            outcomes = set()
            for d in range(11):
                for j in range(d + 1):
                    outcomes.add(
                        1 if k + j >= positive[m + d] else 2 if k + j < negative[m + d] else 4
                    )
            assert pairs[m, k] == sum(outcomes)

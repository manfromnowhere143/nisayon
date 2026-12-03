"""Counterexamples against conflating prediction fit, regret and acceptance."""

from fractions import Fraction
from itertools import product

import pytest

from nisayon.engine.predictive import assess_predictive_sufficiency as assess


def run(losses, admissibility=None, tolerance=0, ceiling=1000):
    return assess(
        losses,
        admissibility=admissibility
        or {s: {a: "admissible" for a in row} for s, row in losses.items()},
        regret_tolerance=tolerance,
        absolute_loss_ceiling=ceiling,
    )


def exact(value):
    return Fraction(int(value["numerator"]), int(value["denominator"]))


def test_shared_uncertainty_cancels_in_contrast_but_not_absolute_loss():
    losses = {"low": {"a": 0, "b": 1}, "high": {"a": 999, "b": 1000}}
    report = run(losses)
    assert report["candidate_actions"] == ["a"]
    assert exact(report["bounds"]["a"]["worst_regret"]) == 0
    # An independent-coordinate box would incorrectly give a regret of 998.
    assert run(losses, ceiling=998)["candidate_actions"] == []


def test_tiny_error_can_reverse_choice_and_witness_is_preserved():
    report = run({"one": {"a": 0, "b": 0.001}, "two": {"a": 0.001, "b": 0}})
    assert report["candidate_actions"] == []
    assert report["bounds"]["a"]["regret_witnesses"] == [{"scenario": "two", "comparator": "b"}]


def test_zero_regret_does_not_override_missing_or_negative_admissibility():
    losses = {"one": {"a": 1, "b": 1}}
    for status in ("inadmissible", "unknown"):
        report = run(losses, {"one": {"a": status, "b": status}})
        assert report["status"] == "no_shared_declared_admissible_action"
        assert report["candidate_actions"] == []


def test_unknown_comparator_cannot_make_selected_action_look_better():
    report = run({"one": {"a": 1, "b": 0}}, {"one": {"a": "admissible", "b": "unknown"}})
    assert report["candidate_actions"] == []
    assert exact(report["bounds"]["a"]["worst_regret"]) == 1


def test_privileged_per_scenario_feasibility_is_not_shared_policy():
    report = run(
        {"one": {"a": 0, "b": 1}, "two": {"a": 1, "b": 0}},
        {
            "one": {"a": "admissible", "b": "inadmissible"},
            "two": {"a": "inadmissible", "b": "admissible"},
        },
    )
    assert report["candidate_actions"] == []


def test_exhaustive_small_games_against_explicit_hindsight_optima():
    # 729 joint games, all row/column arrangements, including ties and negatives.
    for flat in product((-1, 0, 1), repeat=6):
        losses = {
            "s0": dict(zip("abc", flat[:3], strict=True)),
            "s1": dict(zip("abc", flat[3:], strict=True)),
        }
        report = run(losses, tolerance=2)
        optimum = {s: min(row.values()) for s, row in losses.items()}
        regrets = {a: max(losses[s][a] - optimum[s] for s in losses) for a in "abc"}
        assert report["candidate_actions"] == [
            a for a in "abc" if regrets[a] == min(regrets.values())
        ]
        assert {a: exact(report["bounds"][a]["worst_regret"]) for a in "abc"} == regrets
        assert report == run(dict(reversed(list(losses.items()))), tolerance=2)


def test_threshold_is_exact_even_when_float_subtraction_would_overflow():
    report = run({"s": {"a": 1e308, "b": -1e308}}, tolerance=1e308, ceiling=1e308)
    assert exact(report["bounds"]["a"]["worst_regret"]) == 2 * Fraction(1e308)
    assert not report["bounds"]["a"]["meets_declared_limits"]
    assert report["candidate_actions"] == ["b"]


@pytest.mark.parametrize("bad", [True, float("nan"), float("inf"), "0", None])
def test_non_measurements_refused(bad):
    with pytest.raises(ValueError):
        run({"s": {"a": bad}})


@pytest.mark.parametrize("losses", [{}, {"s": {}}, {"s": {"a": 1}, "t": {"b": 0}}, {" ": {"a": 0}}])
def test_empty_or_mismatched_scenarios_never_certify(losses):
    with pytest.raises(ValueError):
        run(losses)


def test_ties_and_unestablished_authorities_remain_visible():
    report = run({"s": {"a": 1, "b": 1}})
    assert report["candidate_actions"] == ["a", "b"]
    assert report["coverage"] == "not_established"
    assert report["task_confirmation"] == report["physical_authorization"] == "not_assessed"


def test_limits_and_admissibility_are_mandatory():
    with pytest.raises(ValueError):
        run({"s": {"a": 0}}, {"s": {"a": True}})
    with pytest.raises(ValueError):
        run({"s": {"a": 0}}, tolerance=-1)
    with pytest.raises(ValueError):
        assess({"s": {"a": 0}}, admissibility={}, regret_tolerance=0, absolute_loss_ceiling=0)

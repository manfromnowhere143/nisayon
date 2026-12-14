from fractions import Fraction
from itertools import combinations
from pathlib import Path

import pytest

from nisayon.engine.contact_reference import choose, dispatch, dispatch_with_margin, radius


@pytest.fixture(autouse=True)
def example_imports(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]))


def test_closed_edge_and_ambiguous_recovery():
    # Both worlds admit an action. A common observation may not.
    actions = {"low": [0, 5], "high": [4, 10]}
    domain = [0, 10]
    r = radius(actions, domain)
    assert r["radius_half_um"] == 1
    assert choose(r["limit"], Fraction(9, 2)) == "low"
    assert choose(r["limit"], Fraction(4501, 1000)) == "high"
    assert not dispatch(actions, domain, error_um=1)["covered"]
    assert not dispatch(actions, domain, error_um=None)["covered"]
    assert dispatch(actions, [4, 5], error_um=None)["covered"]
    with pytest.raises(ValueError):
        choose(r["limit"], 11)
    with pytest.raises(ValueError):
        choose(r["above"], 4)


def test_greater_available_radius_does_not_preserve_old_policy():
    from examples.qualification.contact_transition.transfer import check_policy

    old = {"a": [-2, 6], "b": [4, 13]}
    new = {"a": [-2, 5], "b": [1, 14]}
    domain = [0, 10]
    assert radius(new, domain)["radius_half_um"] > radius(old, domain)["radius_half_um"]
    greedy = dispatch(old, domain, error_um=0)
    assert check_policy(new, domain, greedy, 0)["status"] == "outside_envelope"
    robust = dispatch_with_margin(old, domain, error_um=0)
    assert robust["margin_half_um"] == 2
    assert check_policy(new, domain, robust["policy"], 0) == {
        "status": "supported",
        "remaining_half_um": 0,
    }
    assert check_policy(old, domain, robust["policy"], 0)["remaining_half_um"] == 2


def test_enumerate_small_domains_against_direct_feasible_action_check():
    from examples.qualification.contact_transition.service_review import independent
    from examples.qualification.contact_transition.transfer import check_policy

    domain = (0, 4)
    intervals = [(i, j) for i in range(-1, 6) for j in range(i, 6)]
    # Every unordered pair of closed intervals, including nested and point ranges.
    for x, y in combinations(intervals, 2):
        actions = {"a": x, "b": y}
        answer = radius(actions, domain)
        for e in (None, 0, Fraction(1, 2), 1, Fraction(3, 2), 2):
            direct = independent(actions, domain, e)
            assert direct == dispatch(actions, domain, error_um=e)["covered"]
            assert direct == (
                answer["status"] == "no_reading_required"
                or (
                    answer["status"] == "finite"
                    and e is not None
                    and 2 * e <= answer["radius_half_um"]
                )
            )
            robust = dispatch_with_margin(actions, domain, error_um=e)
            limit = robust["margin_half_um"]
            if direct:
                for d in (limit, limit + 1):
                    smaller = {
                        k: [2 * a + d, 2 * b - d] for k, (a, b) in actions.items() if b - a >= d
                    }
                    assert independent(smaller, [0, 8], None if e is None else 2 * e) == (
                        d == limit
                    )
                assert check_policy(actions, domain, robust["policy"], e)["status"] == "supported"
            else:
                assert limit is None


def test_reference_loss_and_budget():
    from examples.qualification.contact_transition.service_review import boundary

    cases = boundary({"a": [12_000, 35_000], "b": [25_000, 50_000]})["cases"]
    assert cases["shared_bias_cancelled"]["feasible"]
    assert cases["fixture"]["feasible"]
    assert cases["narrow_without_reading"]["feasible"]
    for key in ("changed_datum", "late_fixture", "direct", "lost_carrier"):
        assert not cases[key]["feasible"]


@pytest.mark.parametrize("bad", [True, -1, 0.2, Fraction(1, 3)])
def test_no_silent_rounding(bad):
    with pytest.raises(ValueError):
        dispatch({"x": [0, 10]}, (0, 10), error_um=bad)

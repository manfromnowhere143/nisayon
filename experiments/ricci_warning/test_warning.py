"""Observation-only decisions and requests at the controller boundary."""

from dataclasses import replace
from types import SimpleNamespace

import pytest

from .actions import Request
from .signals import Sample, Warning


def sample(tick, **changes):
    at = 0.02 * tick
    return replace(
        Sample(
            at - 0.004,
            at,
            (True,) * 4,
            (0.0, 0.0, 0.0),
            25.0,
            (1.0, 0.0, 0.0, 0.0),
            6,
            True,
            False,
        ),
        **changes,
    )


def armed(rule):
    warn = Warning(rule)
    warn.finish(4, True)
    warn.dispatch(5, 1)
    assert warn.miss == 4
    return warn


@pytest.mark.parametrize("accepted,repeats,next_job", [(False, 1, 5), (True, 0, 5), (True, 2, 6)])
def test_loss_requires_adjacent_acceptable_reply(accepted, repeats, next_job):
    warn = Warning("immediate")
    warn.finish(4, accepted)
    warn.dispatch(next_job, repeats)
    assert warn.miss is None
    assert not warn.observe(next_job, sample(next_job))


def test_first_loss_only():
    w = armed("immediate")
    assert w.observe(5, sample(5))
    w.finish(5, True)
    w.dispatch(6, 2)
    assert not w.observe(6, sample(6))
    assert (w.miss, w.fired) == (4, 5)


@pytest.mark.parametrize(
    "change",
    [dict(valid=tuple(i != j for i in range(4))) for j in range(3)]
    + [dict(delivered=0.101), dict(acquired=0.059), dict(acquired=0.11)],
)
def test_invalid_packet_cannot_request(change):
    w = armed("immediate")
    assert not w.observe(5, sample(5, **change))
    assert w.fired is None and w.transfer is None


@pytest.mark.parametrize(
    "change",
    [dict(left_n=4.99), dict(gyro=(0.0, 0.03, 0.0)), dict(quat=(0.995, 0.1, 0, 0))],
)
def test_simple_uses_any_of_three_measurements_once(change):
    assert armed("simple").observe(5, sample(5, **change))
    w = armed("simple")
    assert not w.observe(5, sample(5, left_n=5))
    assert not w.observe(6, sample(6, **change))
    level = armed("level")
    assert not level.observe(5, sample(5))
    assert level.observe(6, sample(6, **change))


def test_rate_change_needs_three_consecutive_samples():
    for start, expected in ((2, False), (3, True)):
        w = armed("rise")
        for t in (start, 4):
            assert not w.observe(t, sample(t, phase=5.98))
        assert w.observe(5, sample(5, gyro=(0.021, 0, 0))) is expected


def test_existing_warnings_do_not_inherit_an_alarm_from_the_future():
    for key in ("support", "bank"):
        w = armed(key)
        assert not w.observe(5, sample(5))
        assert w.observe(6, sample(6, reliable=key != "support", alarm=key == "bank"))


def controller():
    return SimpleNamespace(
        left_landing_anchor=None,
        targets=lambda: (None, None, {"left": [0.0, 0.0, 0.0]}),
        solve=lambda **kw: kw,
    )


@pytest.mark.parametrize("action,first,limit", [("seat", 0.002, 0.002), ("search", 0.0004, 0.007)])
def test_early_foot_request_waits_for_latching(action, first, limit):
    c = controller()
    req = Request(c, action)
    req.begin(5)
    req.issue()
    assert c.targets()[2]["left"][-1] == 0 and req.effective is None
    req.begin(10)
    c.left_landing_anchor = [0, 0, 0]
    assert c.targets()[2]["left"][-1] == -first and req.effective == 10
    req.begin(50)
    assert c.targets()[2]["left"][-1] == -limit
    assert c.left_landing_anchor == [0, 0, 0]
    with pytest.raises(ValueError, match="duplicate"):
        req.issue()
    with pytest.raises(ValueError, match="repeated"):
        req.begin(50)


def test_lower_uses_the_existing_blend_only():
    c = controller()
    request = Request(c, "lower")
    request.begin(3)
    assert c.solve(action="track") == {"action": "track"}
    request.issue()
    options = c.solve(action="track", plant_contact=True)
    assert options == dict(
        action="lower_load", plant_contact=True, action_since=0.06, action_elapsed=0.02
    )
    assert request.effective == 3

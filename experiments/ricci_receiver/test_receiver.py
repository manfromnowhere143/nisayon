"""Faults at the receiver boundary. No pacing or physical actuation in these tests."""

import pytest

from experiments.ricci_receiver.port import Port, encoder, prepare
from experiments.ricci_receiver.protocol import CONDITIONS, ROUTES, assignments, design
from experiments.ricci_receiver.score import paired
from experiments.ricci_timing.contract import PERIOD

KEY = "a" * 64
OLD = [1.0] * 29
NEW = [0.5] * 29


def slot(*times):
    return Port(1, 0, KEY, now=iter(times).__next__)


@pytest.mark.parametrize(("dt", "kind"), [(-1, "worker"), (0, "worker"), (1, "backup")])
def test_worker_edge(dt, kind):
    dest = slot(5, PERIOD + dt, PERIOD + 100)
    dest.offer(KEY, "backup", OLD)
    dest.offer(KEY, "worker", NEW, True)
    source, selected = dest.close()
    assert source == kind and selected["release"] == (kind == "worker")
    assert selected["torque"] == (NEW if kind == "worker" else OLD)


def test_late_choice_cannot_reopen_or_change_later_release():
    dest = slot(PERIOD, PERIOD, PERIOD + 1)
    assert dest.close() == ("none", None)
    dest.offer(KEY, "worker", NEW, True)
    dest.offer(KEY, "backup", OLD)
    assert all(r["after_close"] for r in dest.stored.values())
    with pytest.raises(ValueError):
        dest.close()
    following = Port(2, PERIOD, "b" * 64, now=lambda: 2 * PERIOD)
    with pytest.raises(ValueError):
        following.offer(KEY, "worker", NEW)
    assert following.close() == ("none", None)


def test_owned_payload_and_no_second_vote():
    dest = slot(PERIOD, PERIOD)
    command = OLD.copy()
    dest.offer(KEY, "backup", command)
    command[0] = 88.0
    with pytest.raises(ValueError):
        dest.offer(KEY, "backup", NEW)
    assert dest.close()[1]["torque"] == OLD


def test_reject_early_seal_and_unowned_release():
    dest = slot(PERIOD - 1)
    with pytest.raises(ValueError):
        dest.close()
    with pytest.raises(ValueError):
        dest.offer(KEY, "backup", NEW, True)
    with pytest.raises(ValueError):
        dest.offer(KEY, "worker", [float("nan")] * 29)


def test_rejected_encoder_payload_is_never_evaluated():
    sample = dict(
        tick=8,
        acquired_s=0.016,
        delivered_s=0.02,
        valid=(True, False, True, True),
        joint_velocity=object(),
    )
    with pytest.raises(ValueError, match="unusable"):
        encoder(sample, 1)
    sample.update(valid=(True,) * 4, joint_velocity=NEW)
    assert prepare(OLD, encoder(sample, 1)) == [0.25] * 29
    assert prepare(OLD, encoder(None, 0)) == OLD
    for change in (
        dict(tick=9),
        dict(delivered_s=0.021),
        dict(acquired_s=0.01),
        dict(joint_velocity=[True] * 29),
        dict(joint_velocity=[float("inf")] * 29),
    ):
        with pytest.raises(ValueError):
            encoder(sample | change, 1)
    with pytest.raises(ValueError):
        encoder(None, 1)


def test_prefix_excludes_earlier_state_divergence():
    h = [["a"] * 5, ["a"] * 5]
    newer = [h[0], ["a", "b", "a", "a", "a"]]
    assert paired(h, newer, 1)["matched"]
    for j in (0, 2, 3, 4):
        altered = [h[0], h[1].copy()]
        altered[1][j] = "x"
        assert not paired(h, altered, 1)["matched"]
    assert not paired(h, h[:1], 1)["matched"]


def test_counterbalance_and_protocol_tampering():
    plan = design()
    specs = assignments(plan)
    for condition in CONDITIONS:
        rows = [s for s in specs if s["challenge"] == condition]
        for j in range(3):
            assert sorted(s["route"] for s in rows[j::3]) == sorted(ROUTES)
    plan["order"][0][1] = plan["order"][0][0]
    with pytest.raises(ValueError):
        assignments(plan)

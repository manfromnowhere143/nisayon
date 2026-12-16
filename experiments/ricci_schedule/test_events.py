"""Falsify command and clock claims before enrollment. No physical device."""

import pytest

from experiments.ricci_receiver.port import Port, encoder
from experiments.ricci_receiver.reader import Archive, worker_status
from experiments.ricci_receiver.score import summarize
from experiments.ricci_schedule.events import crossing, decompose, offset, suspend
from experiments.ricci_schedule.rules import groups
from experiments.ricci_schedule.trace import Buffer
from experiments.ricci_state.protocol import NumericalState
from experiments.ricci_timing.contract import PERIOD, job_key
from nisayon.engine.io import digest

K = "a" * 64
T = [1.0] * 29


@pytest.mark.parametrize("delta,expected", [(-1, "worker"), (0, "worker"), (1, "backup")])
def test_inclusive_publication(delta, expected):
    port = Port(8, 0, K, iter([100, PERIOD + delta, PERIOD + 20]).__next__)
    port.offer(K, "backup", T)
    port.offer(K, "worker", [0.0] * 29)
    assert port.close()[0] == expected


def test_same_timestamp_cannot_reopen_or_cross_jobs():
    port = Port(0, 0, K, lambda: PERIOD)
    with pytest.raises(ValueError):
        port.offer("b" * 64, "worker", T)
    assert port.close() == ("none", None)
    port.offer(K, "worker", T)
    assert port.evidence()["worker"]["after_close"]
    with pytest.raises(ValueError):
        port.offer(K, "worker", T)
    with pytest.raises(ValueError):
        port.close()
    assert worker_status(dict(taken=PERIOD, job=None), PERIOD) == "queue_expired"


def test_seed_invalid_and_stale():
    port = Port(0, 0, K, lambda: PERIOD)
    assert encoder(None, 0) is None
    port.offer(K, "backup", T)
    assert port.close()[0] == "seed"
    s = dict(
        tick=8,
        acquired_s=0.016,
        delivered_s=0.020,
        valid=(True, False, True, True),
        joint_velocity=object(),
    )
    with pytest.raises(ValueError):
        encoder(s, 1)
    with pytest.raises(ValueError):
        encoder(s | dict(valid=(True,) * 4, joint_velocity=T), 5)


def test_late_feedback_and_skipped_state():
    class Solver:
        last_solution = object()

    solver = Solver()
    state = NumericalState(solver, K, "A")
    job = dict(epoch=K, tick=4, target=0, observation=None)
    state.begin(job)
    proposed = object()
    solver.last_solution = proposed
    msg = dict(key=job_key(job), tick=4, accept=True)
    with pytest.raises(ValueError):
        state.begin(job | dict(tick=5))
    state.finish(msg, digest(msg), PERIOD + 1)
    state.begin(job | dict(tick=6))
    assert solver.last_solution is proposed
    assert state.previous == 6


def test_real_prefix_stop_and_hypothetical_wait_returns():
    a = Archive.published()
    p, _ = a.read(7)
    r = p["events"][489]
    target = p["origin"] + 489 * PERIOD
    assert decompose(r, target + PERIOD) == dict(
        raw=34566875, scheduled=12506125, excess=22060750, seal_lag=22060750, selection_lag=29708
    )
    for t in (20010000, 42050750):
        assert (
            max(s["published"] for s in r["stored"].values())
            <= r["integrated"]
            <= target + PERIOD
            <= target + t
            <= r["sealed"]
        )
    assert all(not row["issued"]["accept"] for row in p["events"][-3:])
    assert p["trace"]["end"] == "guard" and len(p["events"]) == 493
    assert crossing(r, target + 2 * PERIOD) == "sealed"


def test_no_credit_after_wait_or_last_latch():
    a = Archive.published()
    p, _ = a.read(15)
    result = summarize(p)
    assert result["task"] and not result["joint"]
    assert a.interval(15, 799)["next_simulated_input_nm"] is None
    assert groups([2, 3, 8, 9]) == [[2, 3], [8, 9]]


def test_clock_brackets_and_explicit_overflow():
    class Timer:
        def read(self):
            return (50, 54, 2, 79)

    buf = Buffer(Timer(), 1)
    buf.mark(0, "in")
    buf.mark(0, "out")
    assert buf.export()["dropped"] == 1
    assert offset(Timer().read(), (1, 1)) == (25, 29)
    assert suspend(Timer().read(), (60, 64, 3, 100), (1, 1)) == (7, 15)

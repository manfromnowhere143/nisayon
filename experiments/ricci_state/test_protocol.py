"""Reject ambiguous receipts before writing any controller memory."""

from types import SimpleNamespace

import pytest

from nisayon.engine.io import digest

from ..ricci_timing.contract import PERIOD
from .protocol import NumericalState, receipt

EPOCH = digest("episode")


def call(state, tick, accepted=True):
    job = {"epoch": EPOCH, "tick": tick, "target": tick * PERIOD, "observation": tick}
    key = state.begin(job)
    msg = {"key": key, "tick": tick, "sent": tick * PERIOD + 1, "accept": accepted}
    return msg


def response(msg, lag=1):
    edge = (msg["tick"] + 1) * PERIOD
    return receipt(msg["key"], digest(msg), edge + lag, edge, msg["accept"])


def start(arm="C", before=(1, 2)):
    solver = SimpleNamespace(last_solution=None if before is None else list(before), estimate=0)
    return NumericalState(solver, EPOCH, arm)


@pytest.mark.parametrize("arm", ["B", "C", "D"])
@pytest.mark.parametrize("accepted", [True, False])
@pytest.mark.parametrize("lag", [-1, 0, 1])
def test_disposition(arm, accepted, lag):
    state = start(arm)
    msg = call(state, 2, accepted)
    state.solver.last_solution[:] = [5, 6]
    state.solver.estimate = 7
    ack = response(msg, lag)
    assert ack["decision"] == ("deadline" if lag > 0 else "eligible" if accepted else "veto")
    state.finish(msg, ack, 4 * PERIOD)
    assert state.solver.estimate == 7
    expected = [5, 6] if lag <= 0 or arm == "B" else [1, 2] if arm == "C" else None
    assert state.solver.last_solution == expected
    call(state, 4)
    assert state.solver.last_solution == expected


def test_exact_pre_call_even_after_an_unselected_update():
    state = start()
    msg = call(state, 1, False)
    state.solver.last_solution = [3, 4]
    state.finish(msg, response(msg, 0), 2 * PERIOD)
    msg = call(state, 2)
    state.solver.last_solution = [9, 10]
    state.finish(msg, response(msg), 4 * PERIOD)
    assert state.solver.last_solution == [3, 4]


@pytest.mark.parametrize(
    "invalid",
    [
        None,
        {},
        "digest",
        {"key": digest("other")},
        {"reply": digest("other")},
        {"validated": True},
        {"validated": 0},
        {"validated": 100 * PERIOD},
        {"decision": "eligible"},
        {"decision": None},
        {"extra": False},
    ],
)
def test_bad_feedback_cannot_release_or_mutate(invalid):
    state = start()
    msg = call(state, 1)
    state.solver.last_solution = [7]
    feedback = response(msg) | invalid if invalid and isinstance(invalid, dict) else invalid
    with pytest.raises(ValueError):
        state.finish(msg, feedback, 3 * PERIOD)
    with pytest.raises(ValueError, match="outstanding"):
        call(state, 2)
    assert state.solver.last_solution == [7]


def test_stale_feedback_before_and_after_next_call():
    state = start()
    msg = call(state, 2)
    ack = response(msg)
    state.finish(msg, ack, 4 * PERIOD)
    with pytest.raises(ValueError):
        state.finish(msg, ack, 4 * PERIOD)
    with pytest.raises(ValueError):
        call(state, 2)
    with pytest.raises(ValueError):
        state.begin({"epoch": "other", "tick": 3})
    later = call(state, 4)
    state.solver.last_solution = [9]
    for wrong in (msg, later):
        with pytest.raises(ValueError):
            state.finish(wrong, ack, 6 * PERIOD)
        assert state.solver.last_solution == [9]


def test_absent_vector_restores_absence():
    state = start(before=None)
    msg = call(state, 1)
    state.solver.last_solution = [2]
    state.finish(msg, response(msg), 3 * PERIOD)
    assert state.solver.last_solution is None


@pytest.mark.parametrize("arm", ["A", "E"])
def test_legacy_digest_and_unconditional_cold(arm):
    state = start(arm)
    for t in (1, 3):
        msg = call(state, t)
        assert (state.solver.last_solution is None) == (arm == "E")
        state.solver.last_solution = [8]
        with pytest.raises(ValueError):
            state.finish(msg, response(msg), 5 * PERIOD)
        state.finish(msg, digest(msg), 5 * PERIOD)
        assert state.solver.last_solution == [8]

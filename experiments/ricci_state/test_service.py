"""Check the actual OSQP inputs, sensor carry and boundaries of the result reader."""

import pytest

from nisayon.engine.io import digest

from ..ricci_timing.contract import PERIOD, request
from ..ricci_timing.review import checked
from .audit import follows_plan
from .evaluate import inspect_trial
from .pins import PILOT
from .protocol import FEEDBACK, receipt
from .report import longest, measurements
from .study import HERE


def test_age_and_cost_distinctions():
    packet = checked(HERE / "evidence/pilot.json.gz", PILOT)
    record = packet["record"]
    row = inspect_trial(packet, record["spec"], False)
    summary, values = measurements(packet, row)
    assert row["as_planned"]
    assert summary["changed_vector"] == [226, 229]
    assert summary["max_consecutive_vetoes"] == 2
    assert len(summary["all_veto_ticks"]) == 6
    assert summary["max_consecutive_fallbacks"] == 2
    assert summary["applied_selected"] == summary["selected"] - 1
    assert len(values["late_treatment_ns"]) == 2
    assert len(values["checkpoint_ns"]) == 798
    assert min(values["selection_lag_ns"]) >= 0
    assert len(values["iterations"]) == 797
    assert all(t >= 0 for seq in values.values() for t in seq)
    assert longest([]) == 0


def test_extra_stalls_require_fresh_physics():
    lost = {"expired": [227], "driver": [], "deadline": [226]}
    spec = {"holds": [226, 229]}
    assert follows_plan(spec, 228, lost)
    assert not follows_plan(spec, 231, lost)
    assert not follows_plan(spec, 228, {**lost, "deadline": [10, 226]})
    assert not follows_plan(spec, 228, {**lost, "driver": [12]})
    assert follows_plan(spec, 227, {**lost, "expired": []})


def test_next_solver_receives_exact_initialization(monkeypatch):
    osqp = pytest.importorskip("osqp")
    from ..ricci_timing.plant import Plant
    from .worker import Instrument, vector_pin

    calls = []
    initialize = osqp.OSQP.warm_start

    def observe(self, *args, **kwargs):
        calls.append(vector_pin(kwargs["x"]))
        return initialize(self, *args, **kwargs)

    monkeypatch.setattr(osqp.OSQP, "warm_start", observe)
    histories = {}
    for arm in "ABCDE":
        epoch = digest(arm)
        worker = Instrument(epoch, arm)
        last = worker.controller.initial
        plant = Plant(last)
        plant.advance(0)
        decisions = []
        for t in (1, 2):
            job = request(epoch, t, t * PERIOD, "ordinary", last, 0, plant.observation(t))
            calls.clear()
            msg = {**worker.compute(job), "sent": t * PERIOD}
            assert msg["accept"]
            edge = (t + 1) * PERIOD
            validated = edge + int(t == 1)
            ack = digest(msg)
            if arm in FEEDBACK:
                ack = receipt(msg["key"], ack, validated, edge, True)
            report = worker.resolve(msg, ack, validated)
            decisions.append((report, calls.copy()))
            plant.advance(t)
        histories[arm] = decisions
    first = histories["A"][0][0]
    assert first["before"] != first["candidate"]
    for arm, ((diag, initial), (next_diag, following)) in histories.items():
        assert initial == ([] if arm == "E" else [first["before"]])
        assert diag["estimate"] == first["estimate"]
        assert next_diag["estimate"] == histories["A"][1][0]["estimate"]
        if arm in ("A", "B"):
            assert following == [first["candidate"]]
        elif arm == "C":
            assert following == [first["before"]]
        else:
            assert following == []

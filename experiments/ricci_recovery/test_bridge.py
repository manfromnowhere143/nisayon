"""Numerical and budget edges on one reconstructed coupled problem."""

from types import SimpleNamespace

import numpy as np
import pytest

from ..ricci_deadline.constraints import worst
from ..ricci_timing.review import checked
from . import bridge, problems, screen


def problem():
    systems = checked(problems.HERE / "evidence/problems.json.gz", screen.PROBLEMS)
    return next(v["problem"] for v in systems.values() if [10, 380] in v["jobs"])


def attempt(
    policy,
    *,
    valid=True,
    enter=5_000_000,
    launch=6_000_000,
    finish=7_000_000,
    failed_check=False,
    rejected_status=None,
):
    p = problem()
    old = p["warm"]
    engine = bridge.Engine(policy)
    clock = {
        "built": 100,
        "converted": 200,
        "ready": 300,
        "solved": 400,
        "checked": enter,
        "prepared": launch,
        "launch": launch,
        "returned": finish,
        "qualified": finish,
        "failed": finish,
    }
    engine.begin(0, valid, clock)
    controller = SimpleNamespace(last_solution=np.array(old) if old is not None else None)
    args = problems.arrays(p)
    checked_candidates = []

    def qualify(r):
        _, v = worst(p["rows"], r.x.tolist())
        status = r.info.status
        if rejected_status and not checked_candidates:
            status = rejected_status
        qualified = bool(r.info.status_val in (1, 2) and v <= 1 and not failed_check)
        checked_candidates.append(r.x.copy())
        return None, {
            "ok": qualified,
            "max_normalized_constraint_residual": float(v),
            "status": status,
        }

    _, verdict = engine.run(
        controller,
        args["P"].toarray(),
        args["q"],
        args["A"].toarray(),
        args["l"],
        args["u"],
        qualify,
    )
    return engine.log, controller.last_solution, verdict, checked_candidates


@pytest.mark.parametrize(
    ("policy", "path", "computed"),
    [
        ("A", "fallback", 1),
        ("B", "rescue", 2),
        ("C", "rescue", 2),
        ("D", "primary", 1),
        ("X", "shadow", 2),
    ],
)
def test_same_physical_problem_distinct_solver_routes(policy, path, computed):
    log, next_x, meta, points = attempt(policy)
    assert len(points) == computed
    assert log["route"] == path
    assert meta["ok"] == (policy in "BCD")
    if policy != "D":
        np.testing.assert_array_equal(points[0], problem()["rows"]["candidate"])
    np.testing.assert_array_equal(next_x, points[-1] if meta["ok"] else problem()["warm"])


@pytest.mark.parametrize(
    ("options", "path"),
    [
        ({"valid": False}, "ineligible"),
        ({"rejected_status": "primal infeasible"}, "ineligible"),
        ({"enter": 16_000_001}, "reserve"),
        ({"enter": 20_000_000}, "expired"),
        ({"launch": 17_250_001}, "setup_overrun"),
    ],
)
def test_no_rescue_without_eligible_problem_and_time(options, path):
    log, x, meta, points = attempt("C", **options)
    assert log["route"] == path and log["second"] is None
    assert not meta["ok"] and len(points) == 1
    np.testing.assert_array_equal(x, problem()["warm"])


@pytest.mark.parametrize("finish", [18_750_000, 18_750_001, 22_000_000])
def test_cutoff_changes_delivery_but_does_not_undo_qualified_state(finish):
    log, x, meta, points = attempt("C", enter=16_000_000, launch=17_250_000, finish=finish)
    assert log["route"] == ("rescue" if finish == 18_750_000 else "overrun")
    assert meta["ok"] == (finish == 18_750_000)
    assert log["marks"]["qualified"] == finish
    np.testing.assert_array_equal(x, points[-1])


def test_torque_or_dynamics_failure_cannot_be_bypassed():
    log, x, meta, _ = attempt("C", failed_check=True)
    assert not meta["ok"] and log["route"] == "rejected"
    assert log["second"]["ratio"] <= 1
    np.testing.assert_array_equal(x, problem()["warm"])


def test_solver_error_uses_original_fallback(monkeypatch):
    def fail(self, **kwargs):
        raise RuntimeError("test only")

    monkeypatch.setattr(bridge.NumericalSolver, "solve", fail)
    log, x, meta, points = attempt("C")
    assert log["route"] == "rescue_error" and len(points) == 1 and not meta["ok"]
    np.testing.assert_array_equal(x, problem()["warm"])


def test_repeated_osqp_solve_needs_fresh_status():
    p = problem()
    previous = problems.conventional(p, False)
    continued = problems.conventional(p, True)
    assert previous["continued"]["info"]["status"] == "solved"
    assert continued["continued"]["info"]["status"] == "solved inaccurate"
    assert continued["continued"]["settings"]["max_iter"] == 300
    assert continued["continued"]["settings"]["polishing"] == 1
    assert continued["continued"]["settings"]["eps_rel"] == 1e-6


def test_no_error_on_skipped_or_incomplete_sensor_job():
    for reason in ("no_packet", "infeasible_braking_envelope", "solver_setup_error"):
        assert not bridge.eligible({"ok": False, "status": reason}, True)
    assert not bridge.eligible(
        {"ok": False, "status": "solved", "max_normalized_constraint_residual": 1.0}, True
    )

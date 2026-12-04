"""Known optima and adverse outputs exercise every conversion and shared check."""

import json
from dataclasses import replace

import numpy as np
import pytest
from experiments.ricci_brain02.evidence import sha256, write_json

from .audit import checked_rows
from .benchmark import run
from .quality import Problem, assess
from .solvers import METHODS, solve


def control():
    P = np.array([[4.0, 1.0, 0.0], [1.0, 3.0, 0.0], [0.0, 0.0, 2.0]])
    A = np.array(
        [[1.0, 1.0, 0.0], [0.0, 1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 0.0, 2.0]]
    )
    x, y = np.array([1.0, -2.0, 0.5]), np.array([0.4, -0.3, 0.2, 0.0, 0.0])
    lower = np.array([-1.0, -2.0, -np.inf, -np.inf, 1.0])
    upper = np.array([-1.0, np.inf, 1.0, np.inf, 1.0])
    p = Problem(P, -P @ x - A.T @ y, A, lower, upper, np.full(5, 1e-3), np.zeros(3))
    return p, x, y


@pytest.mark.parametrize("method", METHODS)
def test_independent_known_optimum_and_dual_conversion(method):
    p, x, _ = control()
    p.validate()
    result = solve(p, method)
    assert result.success, result.status
    assert assess(p, result.x, result.y)["quality_pass"]
    np.testing.assert_allclose(result.x, x, atol=1e-6, rtol=0)


def test_known_bad_points_cannot_borrow_solver_status():
    p, x, y = control()
    assert assess(p, x, y)["quality_pass"]
    feasible_nonoptimal = x + [-0.2, 0.2, 0]
    assert assess(p, feasible_nonoptimal, y)["original_constraints_pass"]
    assert not assess(p, feasible_nonoptimal, y)["quality_pass"]
    assert not assess(p, x + [0.1, 0, 0], y)["original_constraints_pass"]
    assert not assess(p, x, -y)["quality_pass"]
    assert not assess(p, [float("nan"), 0, 0], y)["quality_pass"]
    assert not assess(p, x, [0])["quality_pass"]
    y[3] = 1
    assert assess(p, x, y)["dual_sign_violation"] == 1


@pytest.mark.parametrize(
    "change",
    [
        {"upper": np.zeros(4)},
        {"lower": np.full(5, np.nan)},
        {"upper": np.full(5, -np.inf)},
        {"tolerances": np.zeros(5)},
        {"P": np.array([[4.0, 9.0, 0.0], [1.0, 3.0, 0.0], [0.0, 0.0, 2.0]])},
    ],
)
def test_invalid_problems_refuse(change):
    p, _, _ = control()
    with pytest.raises(ValueError):
        replace(p, **change).validate()


def test_problem_roundtrip(tmp_path):
    p, _, _ = control()
    target = tmp_path / "problem.npz"
    np.savez(target, **{k: getattr(p, k) for k in p.__dataclass_fields__})
    loaded = Problem.load(target)
    np.testing.assert_array_equal(loaded.P, p.P)


@pytest.fixture
def retained_control(tmp_path):
    p, x, y = control()
    capture = tmp_path / "capture"
    capture.mkdir()
    matrix = capture / "control.npz"
    np.savez(
        matrix, **{k: getattr(p, k) for k in p.__dataclass_fields__}, original_x=x, original_y=y
    )
    write_json(
        capture / "capture.json",
        {
            "complete": True,
            "variant": "control",
            "matrices": [
                {
                    "case": "known-optimum",
                    "tick": 0,
                    "matrix": matrix.name,
                    "sha256": sha256(matrix),
                    "original_accepted": True,
                    "original_status": "constructed",
                }
            ],
        },
    )
    out = tmp_path / "benchmark"
    run([capture], out, ["piqp_dense"], repetitions=1)
    return out


def test_complete_artifact_audit(retained_control):
    _, rows = checked_rows(retained_control)
    assert len(rows) == 1 and rows[0]["quality"]["quality_pass"]


@pytest.mark.parametrize("mutation", ["duplicate", "missing", "wrong_quality", "unassigned"])
def test_report_cannot_hide_assignment_or_diagnostic_changes(retained_control, mutation):
    root = retained_control
    path = root / "results.jsonl"
    row = json.loads(path.read_text())
    if mutation == "duplicate":
        path.write_text(path.read_text() * 2)
    elif mutation == "missing":
        path.write_text("")
    else:
        if mutation == "wrong_quality":
            row["quality"]["objective"] += 1
        else:
            row["case"] = "other"
        path.write_text(json.dumps(row) + "\n")
    protocol = json.loads((root / "protocol.json").read_text())
    protocol["results_sha256"] = sha256(path)
    write_json(root / "protocol.json", protocol)
    with pytest.raises(ValueError):
        checked_rows(root)


def test_solution_tampering_refuses(retained_control):
    root = retained_control
    row = json.loads((root / "results.jsonl").read_text())
    (root / row["solution"]).write_bytes(b"different")
    with pytest.raises(ValueError, match="solution differs"):
        checked_rows(root)

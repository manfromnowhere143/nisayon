"""Adverse controls for offline physical measurement; no robot is operated."""

import dataclasses
import hashlib
import itertools
import os
import random
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import pytest

from nisayon.instrumentation.clocks import Marker, fit_clock
from nisayon.instrumentation.measurement import BoundedObservation, compare_upper_bound
from nisayon.instrumentation.rtde import audit_rtde_csv

SHA = "a" * 64


def fit(markers, drift=100_000_000):
    return fit_clock(
        tuple(markers),
        source_clock="camera/session-a",
        target_clock="host/session-b",
        max_drift_ppb=drift,
    )


def marker(x, lo, hi):
    return Marker(x, lo, hi, SHA)


def test_exact_shared_event_clock_and_expired_calibration():
    clock = fit([marker(100, 210, 210), marker(200, 320, 320)])
    assert clock.map_interval(150, 150) == (265, 265)
    assert clock.map_interval(150, 160) == (265, 276)
    with pytest.raises(ValueError):
        clock.map_interval(201, 201)


def test_zero_rate_and_zero_width_degenerate_sets_are_supported():
    assert fit([marker(0, 10, 10), marker(1000, 1010, 1010)], drift=0).map_interval(1, 1) == (
        11,
        11,
    )
    assert fit([marker(0, 10, 12), marker(1000, 1010, 1012)], drift=0).map_interval(1, 1) == (
        11,
        13,
    )


def test_every_feasible_grid_model_is_enclosed_independently():
    markers = [marker(0, 100, 105), marker(100, 201, 204), marker(200, 302, 307)]
    clock = fit(markers)
    witnesses = 0
    for rate, offset in itertools.product(range(90, 111), range(10000, 10501, 5)):
        a, b = Fraction(rate, 100), Fraction(offset, 100)
        if all(m.target_lower_ns <= a * m.source_ns + b <= m.target_upper_ns for m in markers):
            witnesses += 1
            for t in (0, 1, 73, 99, 100, 199, 200):
                lo, hi = clock.map_interval(t, t)
                assert lo <= a * t + b <= hi
    assert witnesses > 20


def test_clock_extrema_match_independent_line_intersection_oracle():
    # Alternative algorithm: enumerate all boundary-line intersections, then
    # filter every constraint. It neither clips polygons nor calls fit internals.
    rng = random.Random(20261203)
    for _ in range(100):
        markers = [
            marker(x, x + 100 - rng.randrange(6), x + 100 + rng.randrange(6))
            for x in (0, 20, 40, 100)
        ]
        constraints = [(1, 0, Fraction(11, 10)), (-1, 0, Fraction(-9, 10))]
        for m in markers:
            constraints.extend(
                [
                    (m.source_ns, 1, Fraction(m.target_upper_ns)),
                    (-m.source_ns, -1, Fraction(-m.target_lower_ns)),
                ]
            )
        vertices = []
        for (a, b, c), (d, e, f) in itertools.combinations(constraints, 2):
            determinant = a * e - b * d
            if determinant == 0:
                continue
            rate, offset = (c * e - b * f) / determinant, (a * f - c * d) / determinant
            if all(j * rate + k * offset <= limit for j, k, limit in constraints):
                vertices.append((rate, offset))
        assert vertices
        clock = fit(markers)
        for t0, t1 in ((0, 0), (1, 17), (20, 40), (99, 100)):
            values = [rate * t + offset for rate, offset in vertices for t in (t0, t1)]
            lo, hi = min(values), max(values)
            assert clock.map_interval(t0, t1) == (
                lo.numerator // lo.denominator,
                -(-hi.numerator // hi.denominator),
            )


def test_epoch_translation_preserves_sub_float_ulp_precision_and_marker_order():
    data = [marker(0, 10, 11), marker(100, 111, 112)]
    a = fit(data)
    epoch = 10**18
    b = fit(
        [
            marker(m.source_ns + epoch, m.target_lower_ns + epoch, m.target_upper_ns + epoch)
            for m in data
        ]
    )
    assert tuple(x - epoch for x in b.map_interval(epoch + 50, epoch + 50)) == a.map_interval(
        50, 50
    )
    assert fit(reversed(data)).calibration_sha256 == a.calibration_sha256
    # A binary64 epoch cannot distinguish this 1 ns measurement.
    assert float(epoch) == float(epoch + 1)


@pytest.mark.parametrize(
    "markers",
    [
        [marker(0, 100, 101), marker(100, 90, 91)],
        [marker(0, 100, 101), marker(0, 100, 101)],
        [marker(0, 0, 0)],
        [marker(0, 10, 10), marker(100, 110, 110), marker(200, 240, 240)],
    ],
)
def test_impossible_or_unidentified_clock_refuses_without_dropping_markers(markers):
    with pytest.raises(ValueError):
        fit(markers)


@pytest.mark.parametrize("value", [True, 1.5, -1, 2**63])
def test_clock_does_not_coerce_unsupported_timestamps(value):
    with pytest.raises(ValueError):
        marker(value, 10, 11)


def audit(raw, **kwargs):
    return audit_rtde_csv(
        raw, period_ns=8_000_000, tolerance_ns=100, required_fields=("actual_q_0",), **kwargs
    )


def test_ur_wire_format_gap_and_incomplete_outcome():
    raw = b"timestamp actual_q_0\r\n1.0 0\r\n1.008 0.1\r\n1.024 0.2\r\n"
    result = audit(raw)
    assert result["raw_sha256"] == hashlib.sha256(raw).hexdigest()
    assert result["status"] == "violated"
    assert result["interval_violation_count"] == 1
    assert result["interval_violations"] == [{"row": 2, "lower_ns": 16000000, "upper_ns": 16000000}]
    assert result["capture_completeness"] == result["physical_decision"] == "unresolved"


def test_valid_double_rendering_is_not_silently_rounded_before_comparison():
    result = audit(b"timestamp actual_q_0\n0.17600000000000002 0\n0.18400000000000002 0\n")
    assert result["status"] == "within_declared_interval"
    assert result["first_time"] == {"lower_ns": 176000000, "upper_ns": 176000001}


@pytest.mark.parametrize(
    "raw, reason",
    [
        (b"timestamp timestamp\n0 0\n0.008 0\n", "invalid_or_duplicate_header"),
        (b"timestamp\n0\n0.008\n", "missing_required_fields"),
        (b"timestamp actual_q_0\n0 0\n0.008 nan\n", "invalid_finite_decimal"),
        (b"timestamp actual_q_0\n0 0\n0.008 inf\n", "invalid_finite_decimal"),
        (b"timestamp actual_q_0\n0 0\n0.008 1e999\n", "decimal_outside_supported_range"),
        (b"timestamp actual_q_0\n0 0\n0.008 1e-999\n", "decimal_outside_supported_range"),
        (b"timestamp actual_q_0\n0 0\n0.008\n", "incomplete_or_extra_columns"),
        (b"timestamp actual_q_0\n1 0\n0 0\n", "clock_reset_duplicate_or_reordered_sample"),
        (b"timestamp actual_q_0\n1 0\n1 0\n", "clock_reset_duplicate_or_reordered_sample"),
        (b"timestamp actual_q_0\n0 0\n", "at_least_two_samples_required"),
        (b"timestamp actual_q_0\n-1 0\n0 0\n", "timestamp_outside_supported_range"),
    ],
)
def test_corrupt_capture_cannot_become_a_success(raw, reason):
    result = audit(raw)
    assert result["status"] == "invalid"
    assert reason in result["errors"]
    assert result["physical_decision"] == "unresolved"


def test_all_gap_count_is_retained_when_diagnostic_detail_is_bounded():
    raw = "timestamp actual_q_0\n" + "".join(f"{i * 16 / 1000} 0\n" for i in range(202))
    result = audit(raw.encode())
    assert result["interval_violation_count"] == 201
    assert len(result["interval_violations"]) == 100


def observed(lo=0.001, hi=0.002, **kw):
    return BoundedObservation(
        "relative_displacement",
        "m",
        "gripper",
        lo,
        hi,
        "independent_calibrated_measurement",
        SHA,
        "b" * 64,
        **kw,
    )


def assess(obs):
    return compare_upper_bound(
        obs, maximum=0.002, measurand="relative_displacement", unit="m", frame="gripper"
    )


def test_uncertainty_crossing_never_becomes_point_estimate_acceptance():
    assert assess(observed()) == "supported"
    assert assess(observed(0.001, 0.003)) == "unresolved"
    assert assess(observed(0.003, 0.004)) == "rejected"
    for status in ("occluded", "sensor_invalid", "out_of_distribution", "abstained"):
        assert assess(observed(0, 0, status=status)) == "unresolved"
        assert assess(observed(None, None, status=status)) == "unresolved"


def test_missing_observed_bounds_refuse_and_exact_large_integers_do_not_overflow():
    with pytest.raises(ValueError):
        observed(None, None)
    assert assess(observed(10**400, 10**400)) == "rejected"


@pytest.mark.parametrize(
    "change", [{"unit": "mm"}, {"frame": "camera"}, {"measurand": "motor_current"}]
)
def test_wrong_units_frames_and_proxies_cannot_be_fused_as_displacement(change):
    with pytest.raises(ValueError, match="semantics"):
        assess(dataclasses.replace(observed(), **change))


@pytest.mark.parametrize("value", [float("nan"), float("inf"), True])
def test_invalid_bounds(value):
    with pytest.raises(ValueError):
        observed(value, value)


def test_offline_cli_outside_repository_never_overwrites_capture_or_report(tmp_path):
    path = tmp_path / "capture.csv"
    raw = b"timestamp actual_q_0\n0 0\n0.008 0\n"
    path.write_bytes(raw)
    output = tmp_path / "review.json"
    root = Path(__file__).resolve().parents[2]
    env = {**os.environ, "PYTHONPATH": str(root / "src")}
    command = [
        sys.executable,
        "-m",
        "nisayon.instrumentation",
        str(path),
        "--period-ns",
        "8000000",
        "--tolerance-ns",
        "100",
        "--out",
        str(output),
    ]
    first = subprocess.run(command, cwd=tmp_path, env=env, capture_output=True)
    assert first.returncode == 0, first.stderr
    retained = output.read_bytes()
    second = subprocess.run(command, cwd=tmp_path, env=env, capture_output=True)
    assert second.returncode == 2
    assert output.read_bytes() == retained
    assert path.read_bytes() == raw


def test_offline_cli_refuses_fifo_without_waiting_for_a_writer(tmp_path):
    capture = tmp_path / "fifo"
    os.mkfifo(capture)
    env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[2] / "src")}
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "nisayon.instrumentation",
            str(capture),
            "--period-ns",
            "8000000",
            "--tolerance-ns",
            "100",
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        timeout=5,
    )
    assert result.returncode == 2
    assert b"regular file" in result.stderr

"""Finite-sample metrology controls with an independent enumeration oracle."""

import copy
import itertools
import json
import os
import random
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import pytest

from nisayon.instrumentation.repeatability import audit_repeatability


def observation(lower=10, upper=10, **changes):
    return {
        "measurand": "check_standard_length",
        "unit": "mm",
        "frame": "reference_fixture",
        "method": "calibrated_reading",
        "calibration_sha256": "a" * 64,
        "raw_sha256": "b" * 64,
        "lower": lower,
        "upper": upper,
        "status": "observed",
    } | changes


def packet(bounds=((10, 10), (10, 10)), reference=(10, 10)):
    identity = {
        k: observation()[k] for k in ("measurand", "unit", "frame", "method", "calibration_sha256")
    }
    ref = observation(
        *reference, method="independent_reference", calibration_sha256="c" * 64, raw_sha256="d" * 64
    )
    return {
        "schema": "nisayon.instrumentation.repeatability_input.v1",
        "contract": {
            "protocol_sha256": "e" * 64,
            "configuration_sha256": "f" * 64,
            "measurement_identity": identity,
            "reference_identity": {k: ref[k] for k in identity},
            "planned_trials": [str(i) for i in range(len(bounds))],
            "maximum_absolute_error": 1,
            "maximum_spread": 1,
        },
        "reference": ref,
        "attempts": [
            {"trial_id": str(i), "configuration_sha256": "f" * 64, "observation": observation(*b)}
            for i, b in enumerate(bounds)
        ],
    }


def audit(value):
    return audit_repeatability(json.dumps(value, allow_nan=False).encode())


def bound(result, metric, side):
    value = result[metric][side]
    return Fraction(value["numerator"], value["denominator"])


def test_repeatable_but_biased_readings_fail_reference_check():
    result = audit(packet(((10, 10), (10, 10)), reference=(0, 0)))
    assert result["spread"]["status"] == "within_declared_bounds"
    assert result["maximum_absolute_error"]["status"] == result["status"] == "violated"
    assert result["physical_decision"] == "unresolved"


def test_wide_shared_reference_uncertainty_does_not_shrink_with_repetition():
    for count in (2, 100):
        result = audit(packet(((10, 10),) * count, reference=(0, 20)))
        assert bound(result, "maximum_absolute_error", "upper") == 10
        assert result["status"] == "unresolved"


def test_shared_reference_cannot_take_a_different_value_for_each_trial():
    result = audit(packet(((0, 0), (10, 10)), reference=(0, 10)))
    assert bound(result, "maximum_absolute_error", "lower") == 5


def test_exact_bounds_match_enumeration_of_all_readings_and_one_reference():
    rng = random.Random(20261203)
    for _ in range(60):
        ranges = [(rng.randrange(-3, 4), rng.randrange(3)) for _ in range(4)]
        intervals = [(lo, lo + width) for lo, width in ranges]
        value = packet(intervals[:3], reference=intervals[3])
        result = audit(value)
        spreads, residuals = [], []
        # Twice every candidate value, including half-integers. No audit helpers,
        # interval-extrema formulas, or floating arithmetic enter this oracle.
        for values in itertools.product(*(range(2 * lo, 2 * hi + 1) for lo, hi in intervals)):
            readings, ref = values[:3], values[3]
            spreads.append(max(readings) - min(readings))
            residuals.append(max(abs(reading - ref) for reading in readings))
        assert bound(result, "spread", "lower") == Fraction(min(spreads), 2)
        assert bound(result, "spread", "upper") == Fraction(max(spreads), 2)
        assert bound(result, "maximum_absolute_error", "lower") == Fraction(min(residuals), 2)
        assert bound(result, "maximum_absolute_error", "upper") == Fraction(max(residuals), 2)


def test_large_epoch_translation_does_not_erase_small_measurement_difference():
    epoch = 10**100
    base = audit(packet(((0, 1), (2, 3)), reference=(0, 1)))
    shifted = audit(
        packet(((epoch, epoch + 1), (epoch + 2, epoch + 3)), reference=(epoch, epoch + 1))
    )
    assert base["spread"] == shifted["spread"]
    assert base["maximum_absolute_error"] == shifted["maximum_absolute_error"]


@pytest.mark.parametrize(
    "status",
    ["missing", "unmeasured", "occluded", "sensor_invalid", "out_of_distribution", "abstained"],
)
def test_unavailable_trials_remain_in_denominator_and_cannot_support(status):
    value = packet()
    value["attempts"][0]["observation"].update(lower=None, upper=None, status=status)
    result = audit(value)
    assert result["status"] == "unresolved"
    assert result["counts"] == {"planned": 2, "recorded": 2, "observed": 1}
    assert result["attempts"][0]["observation"]["status"] == status
    assert result["spread"] is None


def test_absent_trial_is_explicit_and_no_trial_becomes_zero():
    value = packet()
    value["attempts"] = []
    result = audit(value)
    assert result["missing_trials"] == ["0", "1"]
    assert result["status"] == "unresolved"
    assert result["spread"] is result["maximum_absolute_error"] is None


def test_no_reference_no_support_even_with_identical_complete_readings():
    value = packet()
    value["reference"].update(status="unmeasured", lower=None, upper=None)
    result = audit(value)
    assert result["status"] == "unresolved"
    assert result["maximum_absolute_error"] is None


def test_a_definite_observed_violation_survives_missing_trials():
    value = packet(((10, 10), (10, 10)), reference=(0, 0))
    value["attempts"].pop()
    assert audit(value)["status"] == "violated"


@pytest.mark.parametrize(
    "mutation",
    [
        lambda v: v["attempts"][0].update(trial_id="not-planned"),
        lambda v: v["attempts"][1].update(trial_id="0"),
        lambda v: v["attempts"][0].update(configuration_sha256="0" * 64),
        lambda v: v["attempts"][0]["observation"].update(calibration_sha256="0" * 64),
        lambda v: v["attempts"][0]["observation"].update(unit="m"),
        lambda v: v["contract"]["reference_identity"].update(frame="camera"),
        lambda v: v["contract"].update(maximum_spread=True),
        lambda v: v["contract"].update(maximum_spread=-1),
        lambda v: v["contract"].update(planned_trials=["0", "0"]),
        lambda v: v["contract"].update(planned_trials=["0"]),
        lambda v: v["attempts"][0]["observation"].update(upper=9),
        lambda v: v["attempts"][0]["observation"].update(confidence=0.99),
        lambda v: v["attempts"].append(copy.deepcopy(v["attempts"][0])),
    ],
)
def test_bad_design_or_semantic_substitution_is_invalid(mutation):
    value = packet()
    mutation(value)
    result = audit(value)
    assert result["status"] == "invalid"
    assert result["errors"]
    assert result["physical_decision"] == "unresolved"


@pytest.mark.parametrize(
    "raw",
    [b'{"schema":1,"schema":2}', b'{"x":NaN}', b'{"x":1e999}', b'{"x":1e-400}', b"[]", b"null"],
)
def test_bad_json_cannot_be_a_measurement(raw):
    assert audit_repeatability(raw)["status"] == "invalid"


def test_cli_roundtrip_and_no_overwrite_outside_repository(tmp_path):
    source = tmp_path / "repetitions.json"
    source.write_text(json.dumps(packet()))
    output = tmp_path / "report.json"
    root = Path(__file__).resolve().parents[2]
    env = {**os.environ, "PYTHONPATH": str(root / "src")}
    command = [
        sys.executable,
        "-m",
        "nisayon.instrumentation",
        str(source),
        "--kind",
        "repeatability",
        "--out",
        str(output),
    ]
    first = subprocess.run(command, cwd=tmp_path, env=env, capture_output=True, timeout=10)
    assert first.returncode == 0, first.stderr
    retained = output.read_bytes()
    assert json.loads(retained)["physical_decision"] == "unresolved"
    second = subprocess.run(command, cwd=tmp_path, env=env, capture_output=True, timeout=10)
    assert second.returncode == 2
    assert output.read_bytes() == retained

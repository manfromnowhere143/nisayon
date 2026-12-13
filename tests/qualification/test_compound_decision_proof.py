"""Controls for finite agreement versus required measurement obligations."""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = ROOT / "examples/qualification/compound_change"
SPEC = importlib.util.spec_from_file_location(
    "compound_decision_proof", EXAMPLE / "decision_proof.py"
)
assert SPEC is not None and SPEC.loader is not None
PROOF = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PROOF)


@pytest.fixture(scope="module")
def result():
    return PROOF.prove(json.loads((EXAMPLE / "decision-proof-protocol.json").read_text()))


@pytest.mark.parametrize(
    ("case", "expected"),
    [
        ("separate_changes", "unresolved"),
        ("combined_supported", "supported"),
        ("combined_rejected", "rejected"),
        ("incompatible_observation", "invalid"),
        ("identified_but_interval_straddles", "unresolved"),
        ("confirmation_absent", "unresolved"),
        ("confirmation_contradiction", "invalid"),
        ("shared_bias", "unresolved"),
    ],
)
def test_measurement_obligations_are_not_model_labels(result, case, expected):
    row = next(row for row in result["cases"] if row["id"] == case)
    assert row["scoped_decision"] == expected
    assert result["deployment_decision"] == "unresolved"
    assert result["coverage"] == "not_established"


def test_identified_model_cannot_bypass_straddling_interval(result):
    row = next(row for row in result["cases"] if row["id"] == "identified_but_interval_straddles")
    assert row["reference_survivors"] == ["additive"]
    assert row["margin_bounds_um"] == [200, 200]
    assert row["measurement_relation"] == "unresolved"
    assert row["reason"] == "measurement_obligation_unresolved"


def test_repeating_a_shared_bias_does_not_remove_opposing_states(result):
    row = next(row for row in result["cases"] if row["id"] == "shared_bias")
    assert len(row["reference_survivors"]) == 2
    assert row["margin_bounds_um"] == [-100, 300]
    assert result["constraint_order_checks"] == 156


def test_conflicting_confirmation_is_not_an_empty_set_proof(result):
    row = next(row for row in result["cases"] if row["id"] == "confirmation_contradiction")
    assert row["reference_survivors"] == ["additive"]
    assert row["joint_survivors_after_confirmation"] == []
    assert row["margin_bounds_um"] is None
    assert row["reason"] == "model_evidence_inconsistent"


def test_worst_case_measurement_precision_is_stricter_than_model_separation(result):
    by_error = {
        row["error_bound_um"]: row["possible_interval_verdicts"] for row in result["precision"]
    }
    assert by_error[99] == {"1200": ["supported"], "1600": ["rejected"]}
    # A lower endpoint on the limit cannot establish rejection.
    assert by_error[100] == {"1200": ["supported"], "1600": ["rejected", "unresolved"]}
    assert by_error[150] == {
        "1200": ["supported", "unresolved"],
        "1600": ["rejected", "unresolved"],
    }
    assert PROOF.relation(1400, 0, 1400) == "supported"
    assert PROOF.relation(None, 0, 1400) == "unresolved"

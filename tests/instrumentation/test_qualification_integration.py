"""Exercise the actual existing evidence engine with captured telemetry bytes."""

import importlib.util
import shutil
import sys
from pathlib import Path

import pytest

from nisayon.engine.io import write_json
from nisayon.qualification import (
    EvidenceState,
    execute_checks,
    export_checks,
    inspect_check_bundle,
    inspect_checks,
)

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "instrumentation_checks", ROOT / "examples/qualification/instrumentation_checks.py"
)
example = importlib.util.module_from_spec(spec)
spec.loader.exec_module(example)


@pytest.fixture
def case(tmp_path):
    root = tmp_path / "evidence"
    root.mkdir()
    model = example.model_at(root)
    inputs = {}
    for key, raw in {
        "capture": b"timestamp actual_q_0\n0 0\n0.008 0\n",
        "confirmation_capture": b"timestamp actual_q_0\n1 0\n1.008 0\n",
    }.items():
        path = root / (key + ".csv")
        path.write_bytes(raw)
        inputs[key] = path
    for key, value in {
        "timing": {"period_ns": 8_000_000, "tolerance_ns": 100, "required_fields": ["actual_q_0"]},
        "scoring": {"required_status": "within_declared_interval", "distinct_capture_bytes": True},
        "runtime": {"python": sys.version},
        "population": {"scope": "exposed synthetic controls, no physical trials"},
    }.items():
        path = root / (key + ".json")
        write_json(path, value)
        inputs[key] = path
    return {
        "model": model,
        "inputs": inputs,
        "handlers": example.HANDLERS,
        "implementation_files": example.implementation_files(),
        "evidence_root": root,
    }


def run(case, name, previous=None):
    return execute_checks(**case, output=case["evidence_root"] / name, previous=previous)


def test_fresh_software_confirmation_and_portable_evidence_preserve_physical_unknowns(
    case, tmp_path
):
    first = run(case, "first")
    assert first["status"] == "completed", first["errors"]
    second = run(case, "second", EvidenceState.from_dict(first["state"]))
    assert {row["check"]: row["action"] for row in second["attempts"]} == {
        "observe": "reuse",
        "confirm": "run",
        "review": "run",
    }
    bundle = tmp_path / "capture.zip"
    export_checks(
        evidence_root=case["evidence_root"],
        execution=case["evidence_root"] / "second",
        output=bundle,
    )
    shutil.rmtree(case["evidence_root"])
    result = inspect_check_bundle(bundle)
    assert result["review_status"] == "verified"
    artifact = result["assessment"]["review"]["artifacts"]["review"]
    assert artifact["software_interval_contract"] == "supported"
    assert artifact["physical_decision"] == artifact["capture_completeness"] == "unresolved"


@pytest.mark.parametrize("change", ["timing", "capture", "confirmation_capture"])
def test_changes_invalidate_affected_evidence_and_cannot_become_acceptance(case, change):
    first = run(case, "first")
    if change == "timing":
        case["inputs"][change].write_text(
            '{"period_ns": 4000000, "tolerance_ns": 100, "required_fields": ["actual_q_0"]}'
        )
    else:
        case["inputs"][change].write_bytes(b"timestamp actual_q_0\n0 0\n0.024 0\n")
    second = run(case, "second", EvidenceState.from_dict(first["state"]))
    actions = {row["check"]: row["action"] for row in second["attempts"]}
    assert actions["confirm"] == "run"
    assert actions["observe"] == ("reuse" if change == "confirmation_capture" else "run")
    inspected = inspect_checks(
        evidence_root=case["evidence_root"], output=case["evidence_root"] / "second"
    )
    assert inspected["artifacts"]["review"]["software_interval_contract"] == "unresolved"
    assert second["deployment_decision"] == "unresolved"


def test_relabelled_same_capture_does_not_supply_second_condition(case):
    case["inputs"]["confirmation_capture"].write_bytes(case["inputs"]["capture"].read_bytes())
    run(case, "same")
    result = inspect_checks(
        evidence_root=case["evidence_root"], output=case["evidence_root"] / "same"
    )
    assert result["artifacts"]["review"]["distinct_capture_bytes"] is False
    assert result["artifacts"]["review"]["software_interval_contract"] == "unresolved"

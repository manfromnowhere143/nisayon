"""Adversarial review of one complete authored study, never an expected-result fixture."""

from __future__ import annotations

import copy
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from nisayon.engine.io import canonical_bytes, file_digest
from nisayon.qualification import DependencyModel, EvidenceState, plan_applicability
from nisayon.qualification.bundle import _pack, _read_bundle
from nisayon.qualification.check_bundle import SCHEMA

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "examples/qualification/compound_change"


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


@pytest.fixture(scope="session")
def packet(tmp_path_factory):
    # One actual execution serves every control. Do not generate another study
    # for each corruption or compare against a hand-written accepted packet.
    runner = module("_compound_test_producer", HERE / "run.py")
    out = tmp_path_factory.mktemp("compound-review") / "packet"
    runner.run_study(out, verify_result=False)
    return out


@pytest.fixture(scope="session")
def checker():
    return module("_compound_test_verifier", HERE / "verify.py")


@pytest.fixture
def altered(packet, tmp_path):
    target = tmp_path / "packet"
    shutil.copytree(packet, target)
    return target


def load(path):
    return json.loads(path.read_bytes())


def write(path, value):
    path.write_bytes(canonical_bytes(value) + b"\n")


def index_pin(root):
    return file_digest(root / "index.json")


def row_entry(root, case="interaction", config="AB", arm="full_rerun"):
    index = load(root / "index.json")
    entry = next(
        x for x in index["rows"] if (x["case"], x["config"], x["arm"]) == (case, config, arm)
    )
    return index, entry, load(root / entry["path"])


def save_row(root, index, entry, row):
    write(root / entry["path"], row)
    entry["sha256"] = file_digest(root / entry["path"])
    write(root / "index.json", index)


def test_actual_packet_has_complete_quality_and_finite_scope(packet, checker):
    result = checker.verify(packet, index_pin(packet))
    assert result["status"] == "verified"
    assert result["assignments"] == 72
    for arm in result["per_arm"].values():
        assert arm["decision_counts"] == {"adopt": 19, "reject": 1, "unresolved": 4}
        assert arm["recorded_analytic_observation_calls"] == 46
        assert arm["complete_cost"] is None
        assert arm["decisions"]["interaction"]["AB"] == "reject"
    assert result["comparisons"]["sdk_dependency_baseline"] == {
        "decision_matches": 24,
        "action_matches": 24,
        "comparisons": 24,
    }
    witness = result["reference_witness"]
    assert witness["nominal_predictions"]["AB"] == {"product_um": 1600, "additive_um": 1200}
    assert witness["zero_combined_query_distinguishes"] is False
    assert result["physical_confirmation"] is False


def test_portable_cli_needs_no_producer_or_owner_source(packet, tmp_path):
    reader = tmp_path / "reader.py"
    shutil.copyfile(HERE / "verify.py", reader)
    environment = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    result = subprocess.run(
        [sys.executable, "-B", str(reader), str(packet), "--sha256", index_pin(packet)],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr + result.stdout
    assert json.loads(result.stdout)["status"] == "verified"
    assert not (tmp_path / "run.py").exists()
    assert not (tmp_path / "handlers.py").exists()


def test_proof_review_does_not_call_producer_or_executor(packet, checker, monkeypatch):
    import nisayon.qualification.checks as execution

    def forbidden(*args, **kwargs):
        raise AssertionError("review attempted execution")

    monkeypatch.setattr(execution, "execute_checks", forbidden)
    assert checker.verify(packet, index_pin(packet))["status"] == "verified"


def test_wrong_pin_refuses_before_semantic_review(packet, checker):
    with pytest.raises(ValueError, match="index digest"):
        checker.verify(packet, "0" * 64)


@pytest.mark.parametrize("damage", ["missing", "duplicate", "unknown"])
def test_assignment_cannot_be_resigned_to_hide_a_case(altered, checker, damage):
    index = load(altered / "index.json")
    if damage == "missing":
        index["rows"].pop()
    elif damage == "duplicate":
        index["rows"][-1] = copy.deepcopy(index["rows"][0])
    else:
        index["rows"][-1]["case"] = "invented"
    write(altered / "index.json", index)
    with pytest.raises(ValueError, match="assignment"):
        checker.verify(altered, index_pin(altered))


def test_corruption_fails_even_when_record_is_parseable(altered, checker):
    _, entry, row = row_entry(altered)
    row["software_decision"] = "adopt"
    write(altered / entry["path"], row)
    with pytest.raises(ValueError, match="row digest"):
        checker.verify(altered, index_pin(altered))


def test_resigned_false_acceptance_is_not_an_integrity_success(altered, checker):
    index, entry, row = row_entry(altered)
    row["software_decision"] = "adopt"
    row["artifacts"]["score"]["verdict"] = "supported"
    row["artifacts"]["fresh_score"]["verdict"] = "supported"
    row["artifacts"]["confirm"]["verdict"] = "supported"
    row["artifacts"]["review"]["software_decision"] = "adopt"
    row["artifact_receipts"] = {k: checker.identity(v) for k, v in row["artifacts"].items()}
    save_row(altered, index, entry, row)
    with pytest.raises(ValueError, match="reconstructed artifacts"):
        checker.verify(altered, index_pin(altered))


def test_resigned_self_consistent_wrong_observation_is_refused(altered, checker):
    index, entry, row = row_entry(altered)
    for key in ("observe", "fresh_observe"):
        value = row["artifacts"][key]
        value["raw"]["travel_um"] = 1000
        value["raw"]["end_um"] = value["raw"]["start_um"] + 1000
        value["bounded"].update(lower=950, upper=1050, raw_sha256=checker.identity(value["raw"]))
    row["artifact_receipts"] = {k: checker.identity(v) for k, v in row["artifacts"].items()}
    save_row(altered, index, entry, row)
    with pytest.raises(ValueError, match="reconstructed artifacts"):
        checker.verify(altered, index_pin(altered))


@pytest.mark.parametrize("damage", ["leakage", "unknown_history", "zero_fill"])
def test_missing_history_or_confirmation_cannot_be_manufactured(altered, checker, damage):
    case = (
        "unknown_history"
        if damage == "unknown_history"
        else "missing"
        if damage == "zero_fill"
        else "benign"
    )
    index, entry, row = row_entry(altered, case=case)
    if damage == "leakage":
        row["inputs"]["confirmation"] = copy.deepcopy(row["inputs"]["diagnostic"])
        row["artifacts"]["fresh_observe"] = copy.deepcopy(row["artifacts"]["observe"])
    elif damage == "unknown_history":
        row["inputs"]["history"] = {
            "sequence": ["original", "A", "AB"],
            "reset": "authored stateless endpoint calculation",
            "physical_state_measured": False,
        }
    else:
        value = row["artifacts"]["observe"]
        value["raw"] = {"start_um": 0, "end_um": 0, "travel_um": 0, "origin": "analytic_fixture"}
        value["bounded"].update(
            lower=0, upper=0, status="observed", raw_sha256=checker.identity(value["raw"])
        )
    save_row(altered, index, entry, row)
    with pytest.raises(ValueError):
        checker.verify(altered, index_pin(altered))


def test_missing_confirmation_reservation_is_refused(altered, checker):
    _, _, row = row_entry(altered)
    key = checker.identity(row["inputs"]["confirmation"])
    (altered / "conditions" / "full_rerun" / f"{key}.json").unlink()
    with pytest.raises((ValueError, OSError)):
        checker.verify(altered, index_pin(altered))


@pytest.mark.parametrize("damage", ["zero_complete_cost", "negative_clock", "invented_call"])
def test_unknown_economics_and_counts_cannot_be_promoted(altered, checker, damage):
    index, entry, row = row_entry(altered)
    if damage == "zero_complete_cost":
        row["costs"]["complete_cost"] = 0
    elif damage == "negative_clock":
        row["costs"]["execution_seconds"] = -1
    else:
        row["costs"]["analytic_observation_calls"] = 3
    save_row(altered, index, entry, row)
    with pytest.raises(ValueError):
        checker.verify(altered, index_pin(altered))


@pytest.mark.parametrize("damage", ["missing_current_receipt", "stale_prior_receipt"])
def test_resigned_sdk_receipt_corruption_still_fails(altered, checker, damage):
    index, entry, row = row_entry(altered, config="A", arm="sdk")
    path = altered / row["bundle"]
    header, files, _ = _read_bundle(path, schema=SCHEMA, identity_field="model_sha256")
    assessment = json.loads(files["assessment.json"])
    prefix = "evidence/" + assessment["execution_path"] + "/"
    if damage == "missing_current_receipt":
        state = json.loads(files[prefix + "state.json"])
        state["checks"].pop("observe")
        files[prefix + "state.json"] = canonical_bytes(state)
        execution = json.loads(files[prefix + "execution.json"])
        execution["state"] = state
        files[prefix + "execution.json"] = canonical_bytes(execution)
        row["sdk_state"] = state
    else:
        previous = json.loads(files[prefix + "previous.json"])
        previous["checks"]["reference"]["basis_sha256"] = "0" * 64
        files[prefix + "previous.json"] = canonical_bytes(previous)
    header["files"] = {
        name: {"sha256": checker.sha(raw), "bytes": len(raw)} for name, raw in files.items()
    }
    path.write_bytes(_pack({"bundle.json": canonical_bytes(header), **files}))
    row["bundle_sha256"] = file_digest(path)
    save_row(altered, index, entry, row)
    with pytest.raises(ValueError):
        checker.verify(altered, index_pin(altered))


def test_history_change_invalidates_observations_in_existing_sdk(packet):
    root = packet / "evidence"
    run = root / "sdk/benign/A"
    model = DependencyModel.read(run / "model.json")
    previous = EvidenceState.read(run / "state.json")
    proposed = previous.record()["inputs"]
    proposed["history"] = "0" * 64
    plan = plan_applicability(model, previous, proposed, evidence_root=root)
    assert plan["checks"]["reference"]["action"] == "reuse"
    for key in ("observe", "score", "fresh_observe", "fresh_score", "confirm", "review"):
        assert plan["checks"][key]["action"] == "run"
    proposed["history"] = None
    unknown = plan_applicability(model, previous, proposed, evidence_root=root)
    assert unknown["status"] == "unresolved"
    assert "unknown_input:history" in unknown["obligations"]


@pytest.mark.parametrize("damage", ["missing", "stale"])
def test_existing_sdk_reacquires_missing_or_stale_observations(packet, damage):
    root = packet / "evidence"
    run = root / "sdk/benign/A"
    model = DependencyModel.read(run / "model.json")
    value = EvidenceState.read(run / "state.json").record()
    if damage == "missing":
        value["checks"].pop("observe")
    else:
        value["checks"]["observe"]["artifact"]["sha256"] = "0" * 64
    previous = EvidenceState.from_dict(value)
    plan = plan_applicability(model, previous, value["inputs"], evidence_root=root)
    assert plan["checks"]["observe"]["action"] == "run"
    assert plan["checks"]["score"]["action"] == "run"
    assert plan["checks"]["fresh_observe"]["action"] == "run"


def test_changed_protocol_cannot_resign_the_registered_question(altered, checker):
    protocol = load(altered / "protocol.json")
    protocol["reference"]["limit_um"] = 1700
    write(altered / "protocol.json", protocol)
    index = load(altered / "index.json")
    index["protocol_sha256"] = file_digest(altered / "protocol.json")
    write(altered / "index.json", index)
    with pytest.raises(ValueError, match="frozen protocol"):
        checker.verify(altered, index_pin(altered))

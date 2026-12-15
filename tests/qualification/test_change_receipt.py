"""A successful stage cannot stand in for an independently pinned decision."""

import json
import shutil
import subprocess
import sys

import pytest

from nisayon.engine.io import file_digest
from nisayon.qualification import CaseSpec, change, inspect_change, qualify_change
from nisayon.qualification.example import create_example
from nisayon.review import ReviewError, review, review_change


@pytest.fixture(scope="module")
def decisions(tmp_path_factory):
    root = tmp_path_factory.mktemp("source")
    project = root / "owner"
    create_example(project, clamp=True)
    for candidate in ("candidate", "clamped"):
        cases = []
        for name in ("case.json", "confirmation.json"):
            record = json.loads((project / name).read_bytes())
            record["targets"]["candidate"]["callable"] = candidate
            cases.append(CaseSpec.from_dict(record))
        qualify_change(
            *cases,
            project=project,
            output=root / candidate,
            condition_store=root / f"used-{candidate}",
        )
    project.rename(root / "offline")
    return root


@pytest.fixture
def receipt(decisions, tmp_path):
    for file in (decisions / "candidate").iterdir():
        if file.is_file() and file.name != "result.json":
            shutil.copyfile(file, tmp_path / file.name)
    return tmp_path / "receipt.json"


def test_joined_change_and_stage_are_different_claims(decisions):
    root = decisions / "clamped"
    first = root / "investigation.nisayon.zip"
    assert review(first, expected_sha256=file_digest(first))["software_decision"] == "adopt"
    with pytest.raises(ReviewError):
        review_change(first, expected_sha256=file_digest(first))
    receipt = root / "receipt.json"
    result = review_change(receipt, expected_sha256=file_digest(receipt))
    assert result["stages"] == {"investigation": "adopt", "confirmation": "reject"}
    assert (result["software_decision"], result["deployment_decision"], result["exit_code"]) == (
        "reject",
        "unresolved",
        1,
    )
    child = subprocess.run(
        [
            sys.executable,
            "-I",
            "-m",
            "nisayon.cli",
            "review",
            "receipt.json",
            "--change",
            "--sha256",
            file_digest(receipt),
        ],
        cwd=root,
        capture_output=True,
        check=False,
        timeout=20,
    )
    assert child.returncode == 1 and json.loads(child.stdout) == result


def test_read_exactly_one_receipt(receipt, monkeypatch):
    original = change._record_bytes
    digest = file_digest(receipt)
    calls = []

    def capture(root, name):
        calls.append(name)
        raw = original(root, name)
        if name == "receipt.json":
            receipt.write_bytes(b"{}")
        return raw

    monkeypatch.setattr(change, "_record_bytes", capture)
    with pytest.raises(ReviewError) as refused:
        review_change(receipt, expected_sha256="1" * 64)
    assert refused.value.kind == "pin_mismatch" and calls == ["receipt.json"]
    assert file_digest(receipt) != digest


def test_change_rechecks_capture_even_when_source_disappears(receipt, monkeypatch):
    original = change._record_bytes
    digest = file_digest(receipt)

    def capture(root, name):
        raw = original(root, name)
        if name == "receipt.json":
            receipt.unlink()
        return raw

    monkeypatch.setattr(change, "_record_bytes", capture)
    result = review_change(receipt, expected_sha256=digest)
    assert result["software_decision"] == "adopt" and result["receipt_sha256"] == digest
    assert result["exit_code"] == 0


@pytest.mark.parametrize(
    "damage",
    [
        "protocol",
        "reservations",
        "missing-row",
        "wrong-schema",
        "mislabelled",
        "wrong-condition",
        "wrong-first",
        "unexpected-field",
        "unknown-receipt",
        "non-file",
    ],
)
def test_damaged_adoption_is_refused_even_with_new_outer_digest(receipt, damage):
    record = json.loads(receipt.read_bytes())
    if damage in ("protocol", "reservations"):
        record[damage]["sha256"] = None
    elif damage == "unknown-receipt":
        record["schema"] = "unknown.v2"
    elif damage == "non-file":
        record["protocol"]["path"] = "."
    else:
        path = receipt.parent / "reservations.json"
        rows = json.loads(path.read_bytes())
        for key, row in rows["records"].items():
            if damage == "wrong-schema" and row["purpose"] == "confirmation":
                row["schema"] = "unknown"
            if row["purpose"] == "investigation":
                if damage == "missing-row":
                    rows["records"][key] = None
                if damage == "mislabelled":
                    row["purpose"] = "confirmation"
                if damage == "wrong-condition":
                    row["condition_sha256"] = "0" * 64
                if damage == "wrong-first":
                    row["first_protocol_sha256"] = False
                if damage == "unexpected-field":
                    row["extra"] = True
        path.write_text(json.dumps(rows))
        record["reservations"]["sha256"] = file_digest(path)
    receipt.write_text(json.dumps(record))
    with pytest.raises(ValueError):
        inspect_change(receipt.parent)
    with pytest.raises(ReviewError):
        review_change(receipt, expected_sha256=file_digest(receipt))


@pytest.mark.parametrize("action", ["missing", "contradiction"])
def test_missing_or_disputed_confirmation_stays_unresolved(receipt, action):
    saved = json.loads(receipt.read_bytes())
    if action == "missing":
        saved["bundles"]["confirmation"] = None
    else:
        saved["decision"]["software_decision"] = "reject"
    receipt.write_text(json.dumps(saved))
    result = review_change(receipt, expected_sha256=file_digest(receipt))
    assert result["review_status"] == "decision_mismatch"
    assert (result["software_decision"], result["exit_code"]) == ("unresolved", 3)


def test_pin_required_before_read(tmp_path):
    with pytest.raises(ReviewError) as caught:
        review_change(tmp_path / "missing", expected_sha256="12")
    assert caught.value.kind == "pin_required"

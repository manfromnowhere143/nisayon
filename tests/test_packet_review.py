"""The front door can identify a record without implying a favorable verdict."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

import nisayon.review as api
from nisayon import __version__
from nisayon.engine.io import canonical_bytes
from nisayon.qualification import cli
from nisayon.qualification.bundle import _pack

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/experiments/results"
PAIR = DATA / "g1-observation-2026-12-14/pair.nisayon.zip"
PIN = "b316d9d7cc8abfadd08dd07e9c2a71815a7685abd18ed86f25e00095afb7a263"
LIFT = DATA / "lift-threshold-2026-12-14/observation.nisayon.zip"
DIRECT = "cd8ad0d072a398195e8f611555d0db11fb81119feb271c85b80ae4921bf2512e"
PANELS = DATA / "lift-sender-2026-12-14"
QUOTA = "5bf6c1d78babac96ebbe6fa35fd96d719a97c9cffc172d2e419c47c9071e964e"


def invoke(cwd, module, *args):
    return subprocess.run(
        [sys.executable, "-S", "-m", "nisayon." + module, *args],
        cwd=cwd,
        env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
        capture_output=True,
        text=True,
        timeout=30,
    )


@pytest.mark.parametrize("module", ["cli", "evaluation", "qualification"])
def test_base_help_and_version(tmp_path, module):
    if module == "qualification":
        module = "qualification.cli"
    assert invoke(tmp_path, module, "--help").returncode == 0
    result = invoke(tmp_path, module, "--version")
    assert result.returncode == 0 and __version__ in result.stdout


def test_optional_evaluator_operation(tmp_path):
    controls = invoke(tmp_path, "evaluation", "controls", "--json")
    assert controls.returncode == 0 and json.loads(controls.stdout)
    result = invoke(tmp_path, "evaluation", "normalizer-controls", "--json")
    assert result.returncode == 2 and json.loads(result.stderr)["profile"] == "records"


def test_discovery_tracks_parser_and_guides():
    rows = api.discover()
    commands = {}
    cli.parser(descriptions=commands)
    assert set(commands) <= {row["name"] for row in rows}
    assert all(row["version"] == __version__ and (ROOT / row["guide"]).is_file() for row in rows)
    assert {x["name"] for x in api.discover("QUOTA lift")} >= {"sender-example", "lift-quota"}
    assert not api.discover("nonexistent-example")
    for cmd, filename in (
        ("measurement", "NATIVE_MEASUREMENTS"),
        ("execution", "NATIVE_EXECUTION"),
    ):
        (native,) = api.discover(f"review-native-{cmd}")
        assert native["guide"] == f"docs/{filename}.md"
        assert "MuJoCo" in native["requires"]
    assert "matching checker" in api.discover("review-check-bundle")[0]["requires"]
    assert all(x["command"] for x in rows)


def test_conflicting_workspace_marker_is_not_an_install_diagnostic(tmp_path):
    (tmp_path / "nisayon.json").write_text("{}")
    cmd = invoke(tmp_path, "cli", "doctor")
    assert cmd.returncode == 2 and "Invalid Nisayon identity" in cmd.stderr


def test_unpinned_is_transport_only_and_cli_refuses_silently_changing_scope(tmp_path):
    receipt = invoke(tmp_path, "cli", "review", PAIR, "--identify")
    assert receipt.returncode == 0
    assert json.loads(receipt.stdout) == api.identify(PAIR)
    assert "software_decision" not in json.loads(receipt.stdout)
    for opts, kind in [
        ([], "pin_required"),
        (["--sha256", "0" * 64], "pin_mismatch"),
        (["--identify", "--checkpoint", PIN], "invalid_input"),
        (["--sha256", PIN, "--reading", "1", "--error", "0"], "invalid_input"),
    ]:
        cmd = invoke(tmp_path, "cli", "review", PAIR, *opts)
        assert cmd.returncode == 2 and json.loads(cmd.stderr)["kind"] == kind


def test_route_is_from_captured_bytes(tmp_path, monkeypatch):
    source = tmp_path / "quota.nisayon.zip"
    shutil.copyfile(PAIR, source)
    capture = api.capture

    def replaced(path):
        raw = capture(path)
        path.write_bytes(b"replacement")
        return raw

    monkeypatch.setattr(api, "capture", replaced)
    report = api.review(source, expected_sha256=PIN)
    assert source.read_bytes() == b"replacement"
    assert report["packet"]["reader"] == "drive"
    assert report["result"]["outcome"] == "unresolved"
    assert report["software_decision"] is None and report["deployment_decision"] == "unresolved"


@pytest.mark.parametrize(
    "variant,kind",
    [
        ("unknown", "unknown_schema"),
        ("version", "unsupported_version"),
        ("trailing", "invalid_archive"),
        ("unhashed", "invalid_archive"),
        ("altered", "invalid_evidence"),
        ("index", "invalid_archive"),
    ],
)
def test_routing_hint_cannot_bypass_transport_or_outcome_review(tmp_path, variant, kind):
    with zipfile.ZipFile(PAIR) as z:
        files = {name: z.read(name) for name in z.namelist()}
    header = json.loads(files["bundle.json"])
    if variant == "version":
        header["schema"] = "nisayon.observed_drive.v99"
    elif variant == "unknown":
        header["schema"] = "example.untrusted.v1"
    elif variant == "index":
        header["contract_sha256"] = 1
    elif variant in ("altered", "unhashed"):
        data = canonical_bytes({"outcome": "supported"})
        files["assessment.json"] = data
        if variant == "altered":
            header["files"]["assessment.json"] = {
                "sha256": hashlib.sha256(data).hexdigest(),
                "bytes": len(data),
            }
    files["bundle.json"] = canonical_bytes(header)
    path = tmp_path / "test"
    raw = _pack(files) + (b"x" if variant == "trailing" else b"")
    path.write_bytes(raw)
    if variant == "altered":
        assert api.identify(path)["reader"] == "drive"
    with pytest.raises(api.ReviewError) as caught:
        api.review(path, expected_sha256=hashlib.sha256(raw).hexdigest())
    assert caught.value.kind == kind


def test_source_only_and_checker_identity_are_distinct():
    study = PAIR.with_name("balance.nisayon.zip")
    assert not api.identify(study)["installed"]
    with pytest.raises(api.ReviewError) as caught:
        api.review(
            study,
            expected_sha256="204f77a128042687524e772b6ecb4176e408b454f7151630670906a93f04f01d",
        )
    assert caught.value.kind == "source_required"
    archived = ROOT / "experiments/edpi_phase2/physical/mechanism.nisayon.zip"
    assert api.identify(archived)["recorded_checker_matches"] is False
    with pytest.raises(api.ReviewError) as caught:
        api.review(archived, expected_sha256=hashlib.sha256(archived.read_bytes()).hexdigest())
    assert caught.value.kind == "checker_source_mismatch"


def test_old_slider_review_needs_an_external_checkpoint():
    folder = DATA / "succession-2026-12-13/verification/installed"
    receipt = json.loads((folder / "smoke.json").read_bytes())
    path = folder / "smoke.nisayon.zip"
    pin = receipt["bundle_sha256"]
    for cp, kind in [(None, "checkpoint_required"), ("a" * 64, "invalid_evidence")]:
        with pytest.raises(api.ReviewError) as caught:
            api.review(path, expected_sha256=pin, checkpoint=cp)
        assert caught.value.kind == kind
    assert (
        api.review(path, expected_sha256=pin, checkpoint=receipt["checkpoint"])["status"]
        == "reviewed"
    )


def test_renamed_lift_panels_and_required_companions(tmp_path):
    for name, needed in (("A", []), ("B", ["A.nisayon.zip"])):
        leaf = tmp_path / "renamed"
        shutil.copyfile(PANELS / f"{name}.nisayon.zip", leaf)
        assert api.identify(leaf)["companions"] == needed
    leaf = tmp_path / "packet"
    shutil.copyfile(PANELS / "quota.nisayon.zip", leaf)
    for linked in (False, True):
        if linked:
            (tmp_path / "A.nisayon.zip").symlink_to(PANELS / "A.nisayon.zip")
        with pytest.raises(api.ReviewError) as caught:
            api.review(leaf, expected_sha256=QUOTA)
        assert caught.value.kind == "missing_companion"
    (tmp_path / "A.nisayon.zip").unlink()
    for name in ("A", "B"):
        shutil.copyfile(PANELS / f"{name}.nisayon.zip", tmp_path / f"{name}.nisayon.zip")
    report = api.review(leaf, expected_sha256=QUOTA)
    assert "robust" in report["result"]["original"]
    shutil.copyfile(tmp_path / "B.nisayon.zip", tmp_path / "A.nisayon.zip")
    with pytest.raises(api.ReviewError) as caught:
        api.review(leaf, expected_sha256=QUOTA)
    assert caught.value.kind == "invalid_evidence"


def test_lift_direct_scope_and_bounded_numerical_arguments():
    result = api.review(LIFT, expected_sha256=DIRECT, reading="100", error="1/2")
    assert result["result"]["trials"] == 71
    assert result["result"]["status"] == "incompatible_reading"
    for error in (None, "-0.1", "1e999999999", "1/0", "3" * 101):
        with pytest.raises(api.ReviewError) as caught:
            api.review(LIFT, expected_sha256=DIRECT, reading="0", error=error)
        assert caught.value.kind == "invalid_input"


@pytest.mark.skipif(os.name != "posix", reason="the workspace symlink launcher uses bin/python")
def test_local_launcher_preserves_the_callers_packet_directory(tmp_path):
    checkout = tmp_path / "checkout"
    entry = checkout / "scripts/entry.py"
    entry.parent.mkdir(parents=True)
    shutil.copyfile(ROOT / "scripts/entry.py", entry)
    (checkout / ".venv").symlink_to(Path(sys.prefix), target_is_directory=True)
    recipient = tmp_path / "recipient"
    recipient.mkdir()
    (checkout / "packet").write_bytes(b"wrong workspace copy")
    (recipient / "nisayon.py").write_text('raise RuntimeError("wrong import root")')
    shutil.copyfile(PAIR, recipient / "packet")
    call = subprocess.run(
        [sys.executable, entry, "review", "packet", "--identify"],
        cwd=recipient,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert call.returncode == 0, call.stderr
    assert json.loads(call.stdout)["sha256"] == PIN

"""Adversarial structural controls; a valid register is never qualification."""

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "engineering_check", ROOT / "scripts/check_engineering_standard.py"
)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


@pytest.fixture
def packet(tmp_path):
    # Use the real candidate discovery and dependency parser in a bounded repo.
    subprocess.run(["git", "init", "--quiet", str(tmp_path)], check=True)
    register = json.loads(
        (ROOT / check.DIRECTORY / "decision-register-2026-12-03.json").read_text()
    )
    sources = json.loads((ROOT / check.DIRECTORY / "sources-2026-12-03.json").read_text())
    for row in register["decisions"]:
        row["implementation_paths"] = ["module.py"]
        row["verification_results"] = [{"reference": "control.json"}]
    (tmp_path / "module.py").write_text("pass\n")
    (tmp_path / "control.json").write_text("{}\n")
    (tmp_path / "pyproject.toml").write_text(
        '[project]\ndependencies=["mcp==2.2.0"]\n[build-system]\nrequires=["uv_build==0.11.28"]\n'
    )
    (tmp_path / "apps/instrument").mkdir(parents=True)
    (tmp_path / "apps/instrument/package.json").write_text("{}\n")
    inventory = {
        "schema": "nisayon.engineering.component_inventory.v1",
        "components": [
            {
                "path": p,
                "sha256": hashlib.sha256((tmp_path / p).read_bytes()).hexdigest(),
                "decisions": ["S24"],
                "review_status": "review_pending",
            }
            for p in check.candidates(tmp_path)
        ],
        "dependencies": [
            {
                "name": name,
                "alternatives": ["a", "b"],
                "rationale": "Retained reproduction fixture, not superiority",
                "review_status": "review_pending",
            }
            for name in check.dependencies(tmp_path)
        ],
        "dependency_declarations": check.dependency_declarations(tmp_path),
    }
    return tmp_path, register, sources, inventory


def test_valid_structure_cannot_promote_pending_qualification(packet):
    report = check.validate(*packet)
    assert report["structural_status"] == "valid"
    assert report["engineering_qualification"] == "incomplete"
    assert report["component_body_reviews_pending"] > 0


def test_later_assessment_preserves_the_publication_cutoff(packet):
    root, register, sources, inventory = packet
    # Retained rows may be reviewed after the literature cutoff. Keep this
    # positive fixture internally consistent as those rows acquire later reviews.
    assessed_on = max(row["reviewed_on"] for row in register["decisions"])
    register["assessed_on"] = assessed_on
    register["decisions"][0]["reviewed_on"] = assessed_on
    assert check.validate(*packet)["structural_status"] == "valid"
    sources["sources"][0]["date"] = "2026-12-04"
    assert any(
        error.startswith("source_after_cutoff:")
        for error in check.validate(root, register, sources, inventory)["errors"]
    )


def test_review_cannot_postdate_the_declared_assessment(packet):
    from datetime import date, timedelta

    _, register, _, _ = packet
    assessed_on = max(row["reviewed_on"] for row in register["decisions"])
    register["assessed_on"] = assessed_on
    assert check.validate(*packet)["structural_status"] == "valid"
    register["decisions"][0]["reviewed_on"] = (
        date.fromisoformat(assessed_on) + timedelta(days=1)
    ).isoformat()
    assert "review_after_assessment:S01" in check.validate(*packet)["errors"]


@pytest.mark.parametrize(
    "mutation, expected",
    [
        (lambda r, s, i: r["decisions"].pop(), "all_25_unique_subsystems_required"),
        (
            lambda r, s, i: r["decisions"][0].update(verified_supporting_literature=["invented"]),
            "unknown_literature:S01",
        ),
        (lambda r, s, i: s["sources"][0].update(date="2026-12-04"), "source_after_cutoff:"),
        (
            lambda r, s, i: r["decisions"][0].update(implementation_paths=["../outside"]),
            "missing_or_external_evidence:",
        ),
        (
            lambda r, s, i: r["decisions"][0].update(
                contemporary_alternatives=["only_familiar_choice"]
            ),
            "missing_comparator:S01",
        ),
        (lambda r, s, i: i.update(dependencies=[]), "dependency_without_decision:"),
    ],
)
def test_missing_or_fabricated_register_bindings_fail(packet, mutation, expected):
    root, register, sources, inventory = packet
    mutation(register, sources, inventory)
    report = check.validate(root, register, sources, inventory)
    assert report["structural_status"] == "invalid"
    assert any(error.startswith(expected) for error in report["errors"])


def test_unregistered_code_and_source_drift_remain_visible(packet):
    root, register, sources, inventory = packet
    (root / "unreviewed.py").write_text("pass\n")
    (root / "module.py").write_text("raise ValueError\n")
    report = check.validate(root, register, sources, inventory)
    assert "uninventoried_component:unreviewed.py" in report["errors"]
    assert report["changed_since_inventory"] == ["module.py"]


def test_current_coverage_binds_dated_records_and_preserves_review_drift(packet):
    root, register, sources, inventory = packet
    directory = root / check.DIRECTORY
    directory.mkdir(parents=True)
    basis = {}
    for name, value in (
        ("decision-register-2026-12-03.json", register),
        ("sources-2026-12-03.json", sources),
        ("component-inventory-2026-12-03.json", inventory),
    ):
        raw = json.dumps(value).encode()
        (directory / name).write_bytes(raw)
        basis[name] = hashlib.sha256(raw).hexdigest()
    (root / "new.py").write_text("pass\n")
    sha = hashlib.sha256((root / "new.py").read_bytes()).hexdigest()
    review = json.dumps({"verified_components": {"new.py": sha}}).encode()
    (root / "review.json").write_bytes(review)
    overlay = {
        "schema": "nisayon.engineering.inventory_overlay.v1",
        "captured_on": "2026-12-12",
        "basis": basis,
        "components": [
            {
                "path": "new.py",
                "sha256": sha,
                "decisions": ["S24"],
                "review_status": "bounded_software_verified",
                "review": {
                    "reference": "review.json",
                    "source_sha256": sha,
                    "sha256": hashlib.sha256(review).hexdigest(),
                },
            }
        ],
        "dependencies": [],
        "dependency_declarations": inventory["dependency_declarations"],
    }
    (directory / "component-inventory-current.json").write_text(json.dumps(overlay))
    current = check.current_inventory(root, inventory)
    assert check.validate(root, register, sources, current)["structural_status"] == "valid"
    assert "new.py" not in {row["path"] for row in inventory["components"]}
    (root / "new.py").write_text("raise ValueError\n")
    assert (
        "stale_or_unbound_component_review:new.py"
        in check.validate(root, register, sources, current)["errors"]
    )
    (root / "uninventoried.py").write_text("pass\n")
    assert (
        "uninventoried_component:uninventoried.py"
        in check.validate(root, register, sources, current)["errors"]
    )
    (directory / "sources-2026-12-03.json").write_text("{}\n")
    with pytest.raises(ValueError, match="inventory_overlay_basis_changed"):
        check.current_inventory(root, inventory)


def test_new_dependency_cannot_inherit_an_existing_review(packet):
    root, register, sources, inventory = packet
    (root / "apps/instrument/package.json").write_text('{"dependencies":{"new_dependency":"1"}}\n')
    assert (
        "dependency_without_decision:npm:new_dependency"
        in check.validate(root, register, sources, inventory)["errors"]
    )


def test_scientific_package_filename_is_not_mistaken_for_npm_dependencies(packet):
    root, _, _, _ = packet
    scientific = root / "record/package.json"
    scientific.parent.mkdir()
    scientific.write_text(
        '{"schema":"nisayon.screen.execution-package.v1","dependencies":{"machine":"arm64"}}\n'
    )
    assert "npm:machine" not in check.dependencies(root)


def test_nested_python_dependency_and_build_backend_are_discovered(packet):
    root, register, sources, inventory = packet
    nested = root / "experiments/physical/pyproject.toml"
    nested.parent.mkdir(parents=True)
    nested.write_text(
        "[project]\ndependencies=[\"camera-driver[usb]>=2; sys_platform == 'linux'\"]\n"
        '[build-system]\nrequires=["other-build==3"]\n'
    )
    report = check.validate(root, register, sources, inventory)
    assert "dependency_without_decision:python:camera-driver" in report["errors"]
    assert "dependency_without_decision:python:other-build" in report["errors"]


def test_package_names_follow_pypa_normalization(packet):
    root, _, _, _ = packet
    (root / "pyproject.toml").write_text(
        '[project]\ndependencies=["Some_Pkg.Name[extra] @ https://example.org/wheel.whl"]\n'
    )
    assert check.dependencies(root) == {"python:some-pkg-name"}


def test_changed_verified_component_cannot_retain_current_review_credit(packet):
    root, register, sources, inventory = packet
    for entry in inventory["components"]:
        entry["review_status"] = "bounded_software_verified"
    (root / "module.py").write_text("raise ValueError('changed behavior')\n")
    report = check.validate(root, register, sources, inventory)
    assert report["component_body_reviews_pending"] >= 1


def test_requirements_file_is_an_inventoried_component(packet):
    root, _, _, _ = packet
    (root / "requirements.txt").write_text("physical-backend==2\n")
    assert "requirements.txt" in check.candidates(root)


def bind_review(root, entry):
    raw = json.dumps({"verified_components": {entry["path"]: entry["sha256"]}}).encode()
    (root / "review.json").write_bytes(raw)
    entry.update(
        review_status="bounded_software_verified",
        review={
            "reference": "review.json",
            "sha256": hashlib.sha256(raw).hexdigest(),
            "source_sha256": entry["sha256"],
        },
    )


def test_inventory_refresh_alone_cannot_rebind_a_review(packet):
    root, register, sources, inventory = packet
    entry = next(e for e in inventory["components"] if e["path"] == "module.py")
    bind_review(root, entry)
    assert check.validate(*packet)["structural_status"] == "valid"
    (root / "module.py").write_text("raise ValueError('changed')\n")
    entry["sha256"] = hashlib.sha256((root / "module.py").read_bytes()).hexdigest()
    assert "stale_or_unbound_component_review:module.py" in check.validate(*packet)["errors"]
    entry["review"]["source_sha256"] = entry["sha256"]
    assert "stale_or_unbound_component_review:module.py" in check.validate(*packet)["errors"]


def test_evidence_substitution_and_missing_review_cannot_keep_credit(packet):
    root, _, _, inventory = packet
    entry = inventory["components"][0]
    bind_review(root, entry)
    (root / "review.json").write_text("{}")
    assert check.validate(*packet)["structural_status"] == "invalid"
    del entry["review"]
    assert check.validate(*packet)["structural_status"] == "invalid"


def test_dependency_version_and_marker_drift_is_detected_with_same_name(packet):
    root, _, _, _ = packet
    (root / "pyproject.toml").write_text(
        "[project]\ndependencies=[\"mcp==3; sys_platform == 'linux'\"]\n"
        '[build-system]\nrequires=["uv_build==0.11.28"]\n'
    )
    report = check.validate(*packet)
    assert "dependency_declarations_changed_or_unrecorded" in report["errors"]
    assert not any(e.startswith("dependency_without_decision") for e in report["errors"])


def test_dependency_manifest_cannot_read_outside_workspace(packet, tmp_path_factory):
    root, _, _, _ = packet
    outside = tmp_path_factory.mktemp("outside") / "pyproject.toml"
    outside.write_text("not TOML; reading it would give a different error")
    nested = root / "outside"
    nested.mkdir()
    (nested / "pyproject.toml").symlink_to(outside)
    with pytest.raises(ValueError, match="missing_or_external_file"):
        check.dependencies(root)


def test_physical_models_and_extensionless_programs_are_components(packet):
    root, _, _, _ = packet
    (root / "gripper.xml").write_text('<mujoco model="gripper"/>')
    (root / "run-capture").write_text("#!/bin/sh\nexit 0\n")
    (root / "test-result.xml").write_text('<?xml version="1.0"?><testsuites/>')
    paths = check.candidates(root)
    assert "gripper.xml" in paths
    assert "run-capture" in paths
    assert "test-result.xml" not in paths


@pytest.mark.parametrize("requirement", ["camera===", "camera @ https://example.org/bad\u00a0url"])
def test_selected_parser_refuses_known_bad_dependency_syntax(packet, requirement):
    root, _, _, _ = packet
    (root / "pyproject.toml").write_text("[project]\ndependencies=" + json.dumps([requirement]))
    with pytest.raises(ValueError):
        check.dependencies(root)


def test_qualified_cli_refuses_a_structurally_valid_but_unqualified_workspace(packet):
    root, register, sources, inventory = packet
    directory = root / check.DIRECTORY
    directory.mkdir(parents=True)
    for name, value in (
        ("decision-register", register),
        ("sources", sources),
        ("component-inventory", inventory),
    ):
        (directory / f"{name}-2026-12-03.json").write_text(json.dumps(value))
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/check_engineering_standard.py"),
            "--root",
            str(root),
            "--require-qualified",
        ],
        env=env,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 1, result.stderr
    report = json.loads(result.stdout)
    assert report["structural_status"] == "valid"
    assert report["engineering_qualification"] == "incomplete"

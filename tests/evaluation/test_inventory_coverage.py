"""Measured failure, missing evidence and contradictory evidence must remain distinct."""

import hashlib
import json
from pathlib import Path

import pytest

from nisayon.evaluation.__main__ import main
from nisayon.evaluation.external import (
    assess_inventory,
    inventory_from_external_record,
    native_inventory,
    render_assessment,
)
from nisayon.evaluation.first_case import read_document
from nisayon.evaluation.schema import Malformed

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "docs/experiments/results/lift-v3/bundle.json.gz"
ROBOT = ROOT / "docs/experiments/results/robolab-record-001/summary-distinct-frames.json"
UR5 = ROOT / "docs/reviews/decision-2026-12-15/inventory.json"


@pytest.fixture(scope="module")
def native():
    return read_document(SOURCE)


def screen(record):
    return assess_inventory(native_inventory(record))


def test_missing_and_invalid_witnesses_survive_in_both_orders(native, monkeypatch):
    for i, missing in ((32, 68), (68, 32)):
        with monkeypatch.context() as edit:
            edit.delitem(native["runs"][i]["trace"][13], "observation_sha256")
            edit.delitem(native["runs"][missing]["trace"][13], "task_success")
            edit.setitem(native["runs"][i], "measurement_status", "invalid")
            result = screen(native)
            assert not result["repair_comparison_applicable"]
            assert result["rejected"]
            text = render_assessment(result)
            assert f"runs[{i}].trace[13].observation_sha256" in text
            assert f"runs[{missing}].trace[13].task_success" in text
            assert "measurement not observed" in text
            assert "valid native record" not in text


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("task_success", None),
        ("task_success", 0),
        ("cube_height_m", False),
        ("cube_height_m", float("inf")),
        ("executed_action", [0.0] * 6),
        ("executed_action", [0.0] * 6 + [True]),
        ("observation_sha256", "0" * 63),
        ("policy_state_sha256", None),
        ("next_sim_time_s", False),
        ("state_after_sha256", ""),
        ("observation_capture", {"components": {}}),
        ("step", 37),
    ],
)
def test_last_step_is_obligatory(native, monkeypatch, field, value):
    monkeypatch.setitem(native["runs"][-1]["trace"][-1], field, value)
    result = screen(native)
    assert not result["repair_comparison_applicable"]
    assert f"runs[68].trace[38].{field}" in render_assessment(result)
    assert result["rejected"] is (field == "step")


def test_measured_failure_and_zero_are_observable(native, monkeypatch):
    runs = sorted(native["runs"], key=lambda run: run["task_outcome"] == "failed")
    assert sum(run["task_outcome"] == "failed" for run in runs) == 2
    assert runs[-1]["trace"][-1]["task_success"] is False
    assert runs[-1]["trace"][0]["action_sim_time_s"] == 0
    monkeypatch.setitem(native, "runs", runs)
    assert screen(native)["repair_comparison_applicable"]


def test_component_coverage_and_thresholds(native, monkeypatch):
    stamps = native["runs"][-1]["trace"][-1]["observation_capture"]["components"]
    monkeypatch.delitem(stamps["cube_pos"], "simulation_s")
    monkeypatch.delitem(native["case"]["predicates"], "min_cube_height_m")
    result = screen(native)
    assert not result["repair_comparison_applicable"]
    text = render_assessment(result)
    assert "cube_pos.simulation_s" in text and "min_cube_height_m" in text
    monkeypatch.delitem(stamps, "cube_pos")
    assert not screen(native)["repair_comparison_applicable"]


@pytest.mark.parametrize(
    "key",
    [
        "policy_state_reset",
        "initial_state_sha256",
        "execution_identity_sha256",
        "measurement_status",
        "assignment_role",
        "execution_mode",
        "trace",
    ],
)
def test_last_run_is_obligatory(native, monkeypatch, key):
    monkeypatch.delitem(native["runs"][-1], key)
    result = screen(native)
    assert not result["repair_comparison_applicable"]
    assert "runs[68]" in render_assessment(result)


def test_assignment_membership(native, monkeypatch):
    runs = native["runs"]
    monkeypatch.setitem(native, "runs", runs[:-1])
    assert not screen(native)["repair_comparison_applicable"]
    monkeypatch.setitem(native, "runs", runs[:-1] + [runs[-2]])
    duplicate = screen(native)
    assert duplicate["rejected"] and not duplicate["repair_comparison_applicable"]
    monkeypatch.setitem(native, "runs", runs)
    monkeypatch.setitem(native["confirmation"]["reproduction"], "candidate_run_id", runs[-1]["id"])
    assert screen(native)["rejected"]


def test_legacy_pairs_are_positional_but_explicit_pairs_define_membership(native, monkeypatch):
    conf = native["confirmation"]
    pairs = [
        dict(condition_id=c, reference_run_id=r, candidate_run_id=a)
        for c, r, a in zip(
            conf["condition_ids"], conf["reference_run_ids"], conf["candidate_run_ids"], strict=True
        )
    ]
    monkeypatch.setitem(conf, "candidate_run_ids", conf["candidate_run_ids"][::-1])
    assert screen(native)["rejected"]
    monkeypatch.setitem(conf, "assignments", pairs[::-1])
    assert screen(native)["repair_comparison_applicable"]
    monkeypatch.setitem(conf, "assignments", [])
    broken = screen(native)
    assert broken["rejected"] and not broken["repair_comparison_applicable"]


@pytest.fixture
def inventory(native):
    return native_inventory(native)


def test_labels_alone_are_insufficient(inventory):
    ur5 = json.loads(UR5.read_text())
    ur5["episodes"][0]["fields"] += [
        f
        for f in inventory["episodes"][0]["fields"]
        if f["role"] in ("frozen_candidate", "condition")
    ]
    assert not assess_inventory(ur5)["repair_comparison_applicable"]
    del inventory["direct_measurements"]["native_coverage"]
    result = assess_inventory(inventory)
    assert not result["repair_comparison_applicable"]
    assert any(f["code"] == "coverage_missing" for f in result["findings"])


@pytest.mark.parametrize("status", ["inconsistent", "incomplete", None])
def test_complete_labels_never_override_a_failed_check(inventory, status):
    inventory["consistency"].append({"status": status, "detail": "counterexample"})
    result = assess_inventory(inventory)
    assert result["rejected"] is (status == "inconsistent")
    assert not result["repair_comparison_applicable"]
    assert "counterexample" in render_assessment(result)


@pytest.mark.parametrize("shape", [[], [0], [-1], [True], [44, False], [1.5], "44", None])
def test_reject_malformed_extents_at_both_boundaries(inventory, shape):
    inventory["episodes"][0]["fields"][0]["shape"] = shape
    with pytest.raises(Malformed, match="shape"):
        assess_inventory(inventory)
    robot = json.loads(ROBOT.read_text())
    robot["episodes"][0]["fields"]["actions"]["shape"] = shape
    with pytest.raises(Malformed, match="shape"):
        inventory_from_external_record(robot)


def test_contradictions_and_ambiguous_scope_cannot_pass(inventory):
    episode = inventory["episodes"][0]
    result = assess_inventory(dict(inventory, episodes=[episode, episode]))
    assert not result["repair_comparison_applicable"]
    for key, value in (("steps", 69), ("runs", 68)):
        measured = dict(
            native_coverage=dict(
                inventory["direct_measurements"]["native_coverage"], **{key: value}
            )
        )
        result = assess_inventory(dict(inventory, direct_measurements=measured))
        assert result["rejected"] and not result["repair_comparison_applicable"]
    episode["fields"][0]["shape"][0] += 1
    result = assess_inventory(inventory)
    assert result["rejected"] and not result["repair_comparison_applicable"]
    episode["fields"][0]["hook"] = "post_step"
    with pytest.raises(Malformed, match="hook"):
        assess_inventory(inventory)


def test_no_truthiness_or_empty_finite_checks():
    doc = json.loads(ROBOT.read_text())
    demo = doc["episodes"][0]
    action = demo["fields"]["actions"]
    del action["finite"]
    result = assess_inventory(inventory_from_external_record(doc))
    assert "coverage_incomplete" in render_assessment(result)
    demo["initial_state"]["rows_identical"] = "false"
    with pytest.raises(Malformed, match="boolean"):
        inventory_from_external_record(doc)
    demo["initial_state"]["rows_identical"] = True
    action["values"] = [[1, 2], []]
    with pytest.raises(Malformed, match="action.values"):
        inventory_from_external_record(doc)


def test_cli_scans_native_bytes_and_distinguishes_statuses(capsys, tmp_path, inventory):
    assert main(["external", str(SOURCE), "--json"]) == 0
    answer = json.loads(capsys.readouterr().out)
    assert answer["source"]["sha256"] == hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    assert answer["repair_comparison_applicable"]
    assert answer["native_coverage"] == {"runs": 69, "steps": 3812}
    assert main(["external", str(UR5), "--json"]) == 0
    assert not json.loads(capsys.readouterr().out)["repair_comparison_applicable"]
    path = tmp_path / "test.json"
    inventory["consistency"].append({"status": "inconsistent", "detail": "conflict"})
    path.write_text(json.dumps(inventory))
    assert main(["external", str(path)]) == 1
    assert "conflict" in capsys.readouterr().out
    for payload in ('{"x":1,"x":2}', '{"x":1e-999}', '{"x":1e999}'):
        path.write_text(payload)
        assert main(["external", str(path)]) == 2
        assert "error" in json.loads(capsys.readouterr().err)


def test_terminal_summary_can_expose_a_lost_row_but_cannot_certify_length(native, monkeypatch):
    run = native["runs"][-1]
    monkeypatch.setitem(run, "trace", run["trace"][:-1])
    result = screen(native)
    assert not result["repair_comparison_applicable"] and result["rejected"]
    assert "outcome disagrees with final task_success" in render_assessment(result)
    # With both summaries consistent again only the original raw trace can reveal
    # this truncation. This remains a structural screen.
    monkeypatch.setitem(run, "task_outcome", "failed")
    assert screen(native)["repair_comparison_applicable"]


def test_first_step_and_empty_domains(native, monkeypatch):
    with pytest.raises(Malformed, match="schema"):
        native_inventory(dict(native, schema="bogus"))
    with pytest.raises(Malformed, match="no run"):
        native_inventory(dict(native, runs=[]))
    monkeypatch.setitem(native["runs"][0]["trace"][0], "step", False)
    assert screen(native)["rejected"]
    monkeypatch.setitem(native["runs"][0], "trace", [])
    with pytest.raises(Malformed, match="positive row count"):
        screen(native)


@pytest.mark.parametrize("explicit", [False, True])
@pytest.mark.parametrize("index", [0, 3, 67, 68])
def test_paired_resets_must_match_even_when_each_trace_starts_correctly(
    native, monkeypatch, explicit, index
):
    conf = native["confirmation"]
    if explicit:
        pairs = [
            dict(condition_id=c, reference_run_id=r, candidate_run_id=a)
            for c, r, a in zip(
                conf["condition_ids"],
                conf["reference_run_ids"],
                conf["candidate_run_ids"],
                strict=True,
            )
        ]
        monkeypatch.setitem(conf, "assignments", pairs[::-1])
        monkeypatch.setitem(conf, "reference_run_ids", conf["reference_run_ids"][::-1])
    run = native["runs"][index]
    donor = native["runs"][5]["initial_state_sha256"]
    assert donor != run["initial_state_sha256"]
    monkeypatch.setitem(run, "initial_state_sha256", donor)
    monkeypatch.setitem(run["trace"][0], "state_before_sha256", donor)
    result = screen(native)
    assert result["rejected"] and not result["repair_comparison_applicable"]
    assert run["condition_id"] in render_assessment(result)
    assert "paired initial states differ" in render_assessment(result)


@pytest.mark.parametrize("step", [0, 13, 38])
def test_state_input_must_follow_start_or_preceding_step(native, monkeypatch, step):
    row = native["runs"][-1]["trace"][step]
    monkeypatch.setitem(row, "state_before_sha256", native["runs"][5]["initial_state_sha256"])
    result = screen(native)
    assert not result["repair_comparison_applicable"] and result["rejected"]
    assert f"runs[68].trace[{step}].state_before_sha256" in render_assessment(result)


@pytest.mark.parametrize("value", [False, None, "?", "f" * 63, []])
def test_missing_link_does_not_create_or_hide_a_contradiction(native, monkeypatch, value):
    trace = native["runs"][-1]["trace"]
    monkeypatch.setitem(trace[4], "state_before_sha256", value)
    result = screen(native)
    assert not result["repair_comparison_applicable"] and not result["rejected"]
    monkeypatch.setitem(trace[-1], "state_before_sha256", native["runs"][5]["initial_state_sha256"])
    result = screen(native)
    assert result["rejected"] and not result["repair_comparison_applicable"]
    for index in (4, 38):
        assert f"runs[68].trace[{index}].state_before_sha256" in render_assessment(result)


def test_old_inventory_requires_a_new_scan(inventory):
    inventory["consistency"] = [
        dict(
            check="declared membership and required fields across all recorded steps",
            status="consistent",
        )
    ]
    result = assess_inventory(inventory)
    assert not result["repair_comparison_applicable"] and not result["rejected"]
    assert "state_links_unchecked" in render_assessment(result)


def test_serialized_state_check_is_identified_by_contract_not_display_text(
    inventory, tmp_path, capsys
):
    check = next(
        c for c in inventory["consistency"] if c.get("id") == "nisayon.native.state_links.v1"
    )
    check["check"] = "another description"
    path = tmp_path / "inventory.json"
    for status in ("consistent", "incomplete", "inconsistent"):
        check["status"] = status
        path.write_text(json.dumps(inventory))
        assert main(["external", str(path), "--json"]) == int(status == "inconsistent")
        result = json.loads(capsys.readouterr().out)
        assert result["repair_comparison_applicable"] is (status == "consistent")


def test_consistent_edit_needs_external_evidence(native, monkeypatch):
    trace = native["runs"][-1]["trace"]
    donor = native["runs"][5]["initial_state_sha256"]
    monkeypatch.setitem(trace[12], "state_after_sha256", donor)
    monkeypatch.setitem(trace[13], "state_before_sha256", donor)
    assert screen(native)["repair_comparison_applicable"]

"""Adverse checks on archived evidence. No fresh attempts or timing assertions on this host."""

from copy import deepcopy
from dataclasses import replace

import pytest

from experiments.ricci_receiver.audit import selection, timing
from experiments.ricci_receiver.figure import render
from experiments.ricci_receiver.pins import ASSESSMENT
from experiments.ricci_receiver.protocol import DATA, HERE
from experiments.ricci_receiver.reader import Archive, candidate_path, worker_status
from experiments.ricci_receiver.review import totals
from experiments.ricci_receiver.score import summarize
from experiments.ricci_timing.contract import PERIOD
from experiments.ricci_timing.review import checked


@pytest.fixture(scope="module")
def archive():
    return Archive.published()


def test_same_input_is_allowed_only_on_direct_route(archive):
    via = archive.interval(15, 325)
    direct = archive.interval(17, 325)
    assert via["encoder_stamp"] == direct["encoder_stamp"]
    assert via["backup_nm"] == direct["backup_nm"]
    assert via["qualified"] is None and via["choice"] == "none"
    assert direct["qualified"]["torque"] == direct["backup_nm"]
    assert direct["choice"] == "backup"
    assert via["publication_ns"]["backup"] > PERIOD >= direct["publication_ns"]["backup"]
    assert "driver_reading" not in direct["backup_path_ns"]
    assert direct["worker_path_ns"]["driver_reading"] >= 22_000_000
    assert via["simulated_selection"] == direct["simulated_selection"]
    assert via["measured_motor_torque"] is None


def test_no_suffix_credit_or_invented_latch(archive):
    p, _ = archive.read(14)
    assert summarize(p)["task"] and not summarize(p)["joint"]
    assert archive.interval(14, 799)["next_simulated_input_nm"] is None
    assert archive.interval(14, 32)["first_empty_through_tick"] == 31
    assert archive.interval(14, 0)["encoder_stamp"] is None
    with pytest.raises(ValueError):
        archive.interval(14, 800)


def test_unreached_target_is_distinct_from_no_command(archive):
    p, _ = archive.read(22)
    row = summarize(p)
    assert row["focus"] is None
    assert row["measured"]["outcome"] == "unresolved" and not row["joint"]


@pytest.fixture(scope="module")
def example(archive):
    return archive.read(12)[0]


def test_delivery_cannot_be_backdated(example):
    r = deepcopy(example["events"][31])
    t = example["origin"] + 31 * PERIOD
    r["driver"][1] = t + 19_000_000
    with pytest.raises(ValueError, match="reversed"):
        timing(example["spec"], r, t, t, example["stop"], example["drained"])


def test_candidate_identity_and_selection_are_both_required(example):
    r = deepcopy(example["events"][31])
    edge = example["origin"] + 32 * PERIOD
    last = next(
        e["issued"]["torque"] for e in reversed(example["events"][:31]) if e["issued"]["accept"]
    )
    r["choice"] = "none"
    with pytest.raises(ValueError, match="disagrees"):
        selection(r, edge, last)
    r["choice"] = "backup"
    r["stored"]["backup"]["sha"] = "0" * 64
    with pytest.raises(ValueError, match="different port"):
        selection(r, edge, last)


def test_late_publication_is_distinct_from_late_validation(example):
    r = deepcopy(next(e for e in example["events"] if e["choice"] == "worker"))
    r["choice"] = "backup"
    t = r["job"]["validated"]
    assert worker_status(r, t) == "late_publication"
    assert worker_status(r, t - 1) == "late_validation"
    assert worker_status(dict(r, job=None), t) == "queue_expired"


def test_both_receiver_paths_are_ordered(example):
    for j in (0, 31, 32):
        for worker in (True, False):
            stamps = [t for _, t in candidate_path(example, j, worker=worker)]
            assert stamps == sorted(stamps)


def test_foreign_witness_rejected(archive):
    bad = deepcopy(archive.witness)
    bad["trials"][12]["samples"] = bad["trials"][7]["samples"]
    with pytest.raises(ValueError, match="sensor calendar"):
        replace(archive, witness=bad).read(12)


def test_complete_figure_and_cell_assignment():
    data = checked(DATA / "assessment.json", ASSESSMENT)
    assert render(data) == (HERE / "availability.svg").read_text()
    with pytest.raises(ValueError):
        totals(data["trials"][:-1])


def test_power_intervals_do_not_erase_trials(archive):
    from experiments.ricci_receiver.pins import HOST
    from experiments.ricci_receiver.review import power_windows

    record = checked(DATA / "host.json", HOST)
    assert set(power_windows(archive.study, record)) == {"26", "27", "28"}
    assert len(archive.study.records) == 45
    record["windows"][27]["monotonic_ns"] += 1
    with pytest.raises(ValueError, match="clock duration"):
        power_windows(archive.study, record)


def test_same_completion_total_can_hide_opposite_results(archive):
    from experiments.ricci_receiver.review import followup

    matrix, probe = followup(archive)
    for g in matrix["groups"]:
        assert len(g["trials"]) == 8
        assert len(g["pairs"]) == 12
        assert all(p["matched"] for p in g["pairs"])
        assert sum(r["measured"]["outcome"] == "supported" for r in g["trials"]) == 7
    assert [
        [g[k]["measured"]["outcome"] for k in ("single", "three")] for g in probe["groups"]
    ] == [
        ["supported", "unresolved"],
        ["unresolved", "supported"],
        ["supported", "supported"],
        ["supported", "supported"],
    ]
    stopped = probe["groups"][0]["three"]
    for t in ("354", "355", "356"):
        failed = stopped["exceptions"][t]["failed_rows"][0]
        assert failed["joint"] == "right_ankle_roll_joint"
        assert failed["error"] > failed["tolerance"] == 0.001

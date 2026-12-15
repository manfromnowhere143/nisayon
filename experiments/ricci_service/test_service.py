"""Adverse controls for deadlines, observations, feedback, replay pins and censoring."""

from dataclasses import replace
from functools import lru_cache

import pytest

from experiments.ricci_service.attestation import Stamp, expand
from experiments.ricci_service.eligibility import Window, qualify_backup, qualify_proposal
from experiments.ricci_service.reader import differences, read
from experiments.ricci_service.records import ARCHIVES, load
from experiments.ricci_state.audit import audit
from experiments.ricci_timing.contract import PERIOD

NOW = 3 * PERIOD
S = Stamp(28, 0.056, 0.060, (True,) * 4)
W = Window(1, PERIOD, PERIOD)
LAST = [1.0] * 29
DQ = [0.5] * 29


@pytest.mark.parametrize(
    "lo,hi,state",
    [
        (0, 19, "ready"),
        (20, 20, "ready"),
        (19, 21, "unknown"),
        (20, 21, "unknown"),
        (21, 21, "late"),
    ],
)
def test_bounds(lo, hi, state):
    assert Window(lo, hi, 20).status == state


@pytest.mark.parametrize("lo,hi", [(2, 1), (-1, 2), (False, 1), (1.0, 2)])
def test_bad_bounds(lo, hi):
    with pytest.raises(ValueError):
        Window(lo, hi, 20)


def test_deadline_is_inclusive_at_validation():
    msg = {"accept": True, "release": True, "torque": LAST}
    for age in (PERIOD - 1, PERIOD, PERIOD + 1):
        x = qualify_proposal({"validated": age, "reply": msg}, S, NOW, PERIOD)
        assert x.eligible == x.release_fixture == (age <= PERIOD)
    veto = qualify_proposal(
        {"validated": PERIOD, "reply": msg | {"accept": False, "release": False}}, S, NOW, PERIOD
    )
    assert not veto.eligible and veto.reason == "veto"


@pytest.mark.parametrize(
    "sample,why",
    [
        (None, "unknown"),
        (replace(S, acquired_s=0.019), "stale"),
        (replace(S, delivered_s=0.061), "invalid_time"),
        (replace(S, acquired_s=float("nan")), "invalid_time"),
        (replace(S, valid=(True, 0, True, True)), "invalid_flags"),
        (replace(S, valid=(True, False, True, True)), "invalid_encoders"),
    ],
)
def test_unusable_velocity_never_read(sample, why):
    result = qualify_backup(LAST, object(), sample, NOW, W)
    assert result.torque_nm is None and result.reason == why and not result.eligible


def test_channel_specific_and_readiness():
    sample = replace(S, valid=(False, True, False, False))
    candidate = qualify_backup(LAST, DQ, sample, NOW, W)
    assert candidate.eligible and candidate.torque_nm == (0.25,) * 29
    assert qualify_backup(LAST, DQ, replace(S, acquired_s=0.020), NOW, W).eligible
    assert not qualify_backup(LAST, object(), S, NOW, Window(0, 21, 20)).eligible
    with pytest.raises(ValueError):
        qualify_backup(LAST, [float("nan")] * 29, S, NOW, W)


@lru_cache(maxsize=4)
def run(i):
    return read("N125", i, sensors="attested")


def test_incomplete_interval():
    a = run(8)
    x, y, z = a.rows[-3:]
    assert x.tick == 375 and x.dispatch == "driver" and x.job is None
    assert x.backup.readiness == "unknown" and y.backup.readiness == "late"
    assert x.selection == y.selection == "backup"
    assert x.shadow_choice == y.shadow_choice == "no_qualified_command"
    assert x.next_latch_ns == y.latched_ns and x.next_drive == y.drive_this_interval
    assert z.next_latch_ns is z.next_drive is z.physical_actuator_measurement is None
    assert a.outcome == "unresolved"


def test_divergence():
    for i, j, k in [(6, 7, 36), (6, 8, 337)]:
        d = differences(run(i), run(j))
        assert d["selected"] == d["disposition"] == k
        assert d["applied"] == d["drive"] == d["physics"] == k + 1
        assert d["sensor"] == k + 2


def test_no_claim_from_digest():
    raw = read("N125", 7)
    assert raw.rows[1].sensor.valid is None
    assert raw.rows[1].backup.input_status == "unknown"
    assert run(7).rows[1].sensor.valid == (True,) * 4
    assert run(7).rows[0].shadow_choice == "no_qualified_command"
    assert run(7).rows[36].job.accepted and run(7).rows[36].job.disposition == "deadline"
    assert run(7).rows[36].shadow_choice == "backup"


@pytest.mark.parametrize("trial", [-1, True, 9, 1.0])
def test_bad_trial(trial):
    with pytest.raises(ValueError):
        read("N125", trial)


def test_bad_witness():
    with pytest.raises(ValueError, match="calendar"):
        expand(
            dict(packet="a", ticks=2, outcome="supported", samples="0" * 64),
            "a",
            dict(ticks=2, outcome="supported"),
        )


@pytest.mark.parametrize("fault", ["ack", "key", "velocity", "application", "duplicate", "missing"])
def test_inconsistent_history(fault):
    spec, p, _, _, _ = load("N125", 7, *ARCHIVES["N125"])
    e = p["record"]["events"][1]
    if fault == "ack":
        p["jobs"][1][2] = p["jobs"][0][2]
    elif fault == "key":
        e["job"]["reply"]["key"] = "0" * 64
    elif fault == "velocity":
        p["record"]["events"][36]["velocity"][0] += 0.4
    elif fault == "duplicate":
        p["jobs"].insert(1, p["jobs"][0])
    elif fault == "missing":
        p["jobs"].pop()
    else:
        e["applied"] = "0" * 64
    with pytest.raises(ValueError):
        audit(p, spec)


def test_primary_pairs_have_expected_effect_and_full_horizon():
    left = read("N126", 0, sensors="attested")
    right = read("N126", 1, sensors="attested")
    a, b = left.rows[325], right.rows[325]
    assert len(left.rows) == len(right.rows) == 800
    assert a.job.accepted and a.job.disposition == "deadline" and a.backup.eligible
    assert a.selection == a.shadow_choice == "backup" and b.selection == "proposal"
    assert a.job.worker_torque_nm == b.job.worker_torque_nm
    assert a.job.primal_after == b.job.primal_after
    assert a.latched_ns <= a.backup_window.earliest_ns <= a.backup_window.latest_ns <= a.prepared_ns
    assert a.next_latch_ns == left.rows[326].latched_ns
    assert differences(left, right)["sensor"] == 327


def test_solver_and_memory_independent():
    old = read("N122", 8, sensors="attested")
    new = run(7)
    assert old.identity.solver == new.identity.solver == "osqp"
    assert old.identity.feedback == "disposition" and old.identity.memory == "clear"
    assert new.identity.feedback == "digest" and new.identity.memory == "retain"
    row = old.rows[557]
    assert row.backup_window.earliest_ns > row.edge_ns
    assert old.outcome == "supported" and row.shadow_choice == "no_qualified_command"


def test_malformed_tracing():
    from experiments.ricci_service.protocol import check_capture
    from experiments.ricci_service.reader import STUDIES

    spec, p, _, _, _ = load("N126", 0, *STUDIES["N126"])
    marks = p["backup_bounds"]
    saved = marks[0]
    marks[0] = [1, 2]
    with pytest.raises(ValueError):
        check_capture(p, spec)
    marks[0] = saved
    marks.pop()
    with pytest.raises(ValueError):
        check_capture(p, spec)


def test_trace_off_has_only_outer_bounds():
    r = read("N126", 4, sensors="attested").rows[1]
    assert (r.backup_window.earliest_ns, r.backup_window.latest_ns) == (r.latched_ns, r.prepared_ns)


def test_reader_requires_digest_and_validity():

    from experiments.ricci_service.attestation import REPLAY
    from experiments.ricci_service.records import HERE
    from experiments.ricci_timing.review import checked

    witness = checked(HERE / "evidence/replay.json", REPLAY)
    ref = witness["trials"][0]
    with pytest.raises(ValueError, match="unrelated"):
        expand(ref, "1" * 64, ref)


def test_rejected_encoder_twin_native():
    from experiments.ricci_service.encoder import check
    from experiments.ricci_service.records import HERE
    from nisayon.engine.io import canonical_bytes, decode_json

    expected = decode_json((HERE / "evidence/encoder.json").read_bytes())
    assert canonical_bytes(check()) == canonical_bytes(expected)


def test_replayed_validity_equals_attested():
    from dataclasses import replace

    live = read("N125", 7, sensors="replay")
    attested = run(7)
    assert live == replace(attested, identity=replace(attested.identity, sensor_evidence="replay"))


def test_release_and_observation_clocks_and_pending_input():
    run = read("N126", 3, sensors="attested")
    ident = run.identity
    assert ident.delayed_replies == (325,) and ident.trace_backup
    near, after = run.rows[325:327]
    assert near.sensor.capture_substep == 8 and near.sensor.age_at_release_ns == 4_000_000
    assert near.sensor.tick == 3248
    assert near.target_ns == ident.origin_ns + near.sim_release_ns
    assert near.job.validated_ns > near.edge_ns
    assert near.job.free_ns <= near.job.available_ns <= after.job.sent_ns
    assert near.job.ack_generated_ns <= near.job.ack_received_ns <= near.job.ack_checked_ns
    assert near.backup_parent == 324 and after.backup_parent == 324
    assert near.issued_nm == after.applied_nm != near.job.worker_torque_nm
    assert near.issued_sha256 == after.applied_this_interval
    assert after.physical_actuator_measurement is None
    assert run.rows[-1].next_drive is None and run.rows[-1].next_latch_ns is None


def test_clock_window_can_be_ready_even_when_command_was_unusable():
    r = read("N122", 8, sensors="attested").rows[557]
    assert r.backup_window.status == "late"
    assert r.backup.input_status == "valid" and not r.backup.eligible
    assert r.applied_nm and r.next_latch_ns > r.edge_ns
    raw = read("N126", 3).rows[325]
    assert raw.backup_window.status == "ready"
    assert raw.backup.input_status == "unknown" and not raw.backup.eligible


def test_resolution_exposes_an_interruption_and_no_effect_from_request():
    from experiments.ricci_service.verify import panels

    result = panels()
    assert result["screen"]["1ms-A"]["outcomes"] == {"supported": 23, "unresolved": 1}
    r = result["resolution"][1000]
    assert r["loss"] == r["immediate"] == "unresolved"
    assert r["timely"] == r["continue_loss"] == "supported"
    assert all(v["loss"] == "supported" for k, v in result["resolution"].items() if k != 1000)


def test_panel_does_not_accept_a_copied_index_without_matching_trials(tmp_path):
    from shutil import copytree

    from experiments.ricci_service.pins import RESOLUTION
    from experiments.ricci_service.verify import BASE, load_panel

    target = tmp_path / "resolution"
    copytree(BASE / "resolution", target)
    load_panel("resolution", RESOLUTION, tmp_path)
    (target / "500.json").write_text("{}")
    with pytest.raises(ValueError, match="different reconstruction"):
        load_panel("resolution", RESOLUTION, tmp_path)


def test_held_reply_timeline():
    from experiments.ricci_service.figure import timeline
    from experiments.ricci_service.records import HERE

    assert timeline() == (HERE / "receiver.svg").read_text()


def test_separate_acquisition_requires_own_index_and_sensor_evidence(tmp_path):
    from shutil import copytree

    from experiments.ricci_service import read_acquisition
    from experiments.ricci_service.pins import INDEX
    from experiments.ricci_service.records import HERE

    group = copytree(HERE / "evidence/measured", tmp_path / "separate")
    own = read_acquisition(group, 1, index_sha256=INDEX)
    assert own == read("N126", 1)
    with pytest.raises(ValueError, match="wrong digest"):
        read_acquisition(group, 1, index_sha256="f" * 64)
    with pytest.raises(ValueError, match="attestation"):
        read_acquisition(group, 1, index_sha256=INDEX, sensors="attested")
    (group / "07.start.json").unlink()
    with pytest.raises(ValueError, match="coverage"):
        read_acquisition(group, 1, index_sha256=INDEX)


def test_cannot_read_other_study_as_local_acquisition(monkeypatch):
    from experiments.ricci_service.__main__ import main

    monkeypatch.setattr("sys.argv", ["read", "N125", "2", "--acquisition", "none", "a" * 64])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2

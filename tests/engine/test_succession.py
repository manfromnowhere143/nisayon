"""Consequential controls. These are development velocities, outside the frozen study."""

import json
import os
import subprocess
import sys

import pytest

from nisayon.engine import slider_native
from nisayon.engine import succession as api
from nisayon.engine import succession_review as reader
from nisayon.engine.declarations import DeclarationConflict
from nisayon.engine.io import canonical_bytes, digest
from nisayon.qualification.bundle import _pack, _read_bundle, _sha

BASE = {"kp": 120, "kd": 10, "hold_ms": 1}
BETTER = {**BASE, "kp": 140}
SLOWER = {**BASE, "kp": 140, "hold_ms": 2}
KNOWN = [-100, 50, 200]


@pytest.fixture
def plant():
    if os.getenv("NISAYON_REQUIRE_NATIVE"):
        import mujoco
    else:
        mujoco = pytest.importorskip("mujoco")
    assert mujoco.__version__ == "3.3.2"


def create(path, panel_count=3, base=BASE):
    return api.create_campaign(
        path, base, panels=[[20 * i] for i in range(panel_count)], known_mm_s=KNOWN
    )


def propose(path, report, config):
    return api.enroll(
        path, config, expected_parent=report["head"], expected_checkpoint=report["checkpoint"]
    )


def run(path, report, config):
    return api.resume(path, propose(path, report, config))


def test_accumulation_and_exact_boundaries():
    # Percentages are illustrative. The real protected quantity is peak speed.
    assert 88 >= 90 - 3 and 86 >= 88 - 3 and 86 < 90 - 3

    def metric(peak):
        return dict(peak_m_s=peak, error_m=0.002, rest_m_s=0.0, overshoot_m=0.0)

    groups = {50: [metric(0.625), metric(0.75), metric(0.875)]}
    assert 0.875 - 0.75 < 0.14 and 0.75 - 0.625 < 0.14
    assert reader.obligations(groups, restoration=True) == [[50, "candidate", "root_peak"]]


@pytest.mark.parametrize(
    "bad",
    [
        {"kp": True},
        {"hold_ms": 1.0},
        {"kd": -1},
        {"evaluator": "v2"},
        {"root_peak_increase_um_s": 999999},
        {"allowance": 0.05},
    ],
)
def test_candidate_is_data_only(bad):
    with pytest.raises(ValueError):
        reader.policy({**BASE, **bad})


@pytest.mark.parametrize(
    "panels",
    [
        [[0], [1], [0]],
        [[0], [1], [50]],
        [[200], [0], [1]],
        [[0], [False], [1]],
        [[1], [2]],
        [[1], [], [2]],
    ],
)
def test_reservation_requires_real_distinct_inputs(panels):
    plan = dict(
        schema=reader.SCHEMA,
        id="0" * 32,
        baseline=BASE,
        known_mm_s=KNOWN,
        panels=panels,
        terms=reader.TERMS,
        rule=reader.RULE,
        bindings={},
    )
    with pytest.raises(ValueError):
        reader.inventory(plan)


@pytest.mark.parametrize(
    "field", ["applied", "speed", "velocity_label", "timing", "corrupt_reset", "censor"]
)
def test_independent_step_reader(field, plant):
    bindings = slider_native.bindings()
    c = {**BASE, "kp": 155}
    v = 50
    trace, _ = slider_native.execute(c, v)
    reader._metrics(trace, c, v, bindings["reset"])
    if field == "velocity_label":
        v = 200
        trace["initial"][3] = 0.2
    if field == "speed":
        trace["rows"][-1][1] = 0.0
        trace["rows"][-1][0] = trace["rows"][-2][0]
    if field == "applied":
        trace["rows"][33][3] = 0.0
    if field == "timing":
        c["hold_ms"] = 2
    if field == "corrupt_reset":
        trace["initial"][6] = 1.0
    if field == "censor":
        trace["rows"].pop()
    with pytest.raises(ValueError):
        reader._metrics(trace, c, v, bindings["reset"])


def test_prefix_restart_and_exact_retry(tmp_path, plant):
    path = tmp_path / "campaign"
    initial = create(path)
    assert initial["accepted"] is None
    key = propose(path, initial, BASE)
    with pytest.raises(DeclarationConflict):
        propose(path, initial, BETTER)
    assert key == propose(path, initial, BASE)
    prefix = api.resume(path, key, max_trials=1)
    assert prefix["head"] is None and len(prefix["active"]["trials"]) == 1
    archive = tmp_path / "prefix.nisayon.zip"
    pin = prefix["checkpoint"]
    api.export_campaign(path, archive, expected_checkpoint=pin)
    assert reader.review_campaign(archive, expected_checkpoint=pin) == prefix
    before = (path / "receipts" / "0003.json").read_bytes()
    complete = api.resume(path, key, since=pin)
    assert complete["stages"][0]["trials"][:1] == prefix["active"]["trials"]
    assert (path / "receipts" / "0003.json").read_bytes() == before
    assert complete == api.resume(path, key)
    with pytest.raises(ValueError):
        reader.review_campaign(archive, expected_checkpoint=complete["checkpoint"])
    with pytest.raises(DeclarationConflict):
        api.resume(path, key, since="0" * 64)
    with pytest.raises(ValueError):
        api.inspect_campaign(path, since="0" * 64)
    with pytest.raises(FileExistsError):
        api.export_campaign(path, archive, expected_checkpoint=complete["checkpoint"])


def test_rejected_baseline_is_not_a_parent(tmp_path, plant):
    path = tmp_path / "campaign"
    bad = {**BASE, "kp": 1}
    r = run(path, create(path, base=bad), bad)
    assert r["head"] is None and r["stages"][0]["status"] == "rejected"
    with pytest.raises(ValueError):
        propose(path, r, BETTER)


@pytest.mark.parametrize(
    "fault,verdict",
    [("warning", "invalid"), ("raised", "invalid"), ("nan", "invalid"), ("lost", "unresolved")],
)
@pytest.mark.parametrize("session", [False, True])
def test_spent_observation_cannot_turn_into_a_retry(
    tmp_path, monkeypatch, plant, fault, verdict, session
):
    path = tmp_path / "campaign"
    if session:
        path = api.CampaignSession(path)
    before = run(path, create(path), BASE)
    original = slider_native.execute

    def broken(*args):
        if fault == "raised":
            raise RuntimeError("observed failure")
        trace, cost = original(*args)
        if fault == "warning":
            trace["warnings"] = 1
        else:
            trace["rows"][-1][0] = None if fault == "lost" else float("nan")
        return trace, cost

    h = propose(path, before, BETTER)
    with monkeypatch.context() as m:
        m.setattr(slider_native, "execute", broken)
        api.resume(path, h, max_trials=1)
    after = api.resume(path, h)
    stage = after["stages"][-1]
    assert after["head"] == before["head"] and stage["status"] == verdict
    assert len(stage["trials"]) == len(stage["attempts"]) == 6
    assert not stage["advance"]


@pytest.mark.parametrize("session", [False, True])
def test_sibling_writers_and_reconfirmation(tmp_path, plant, session):
    path = tmp_path / "campaign"
    if session:
        path = api.CampaignSession(path)
    base = run(path, create(path), BASE)
    command = """
import json,sys
from nisayon.engine.succession import enroll,DeclarationConflict
try:
 print(enroll(sys.argv[1],json.loads(sys.argv[2]),expected_checkpoint=sys.argv[3],expected_parent=sys.argv[4]))
except DeclarationConflict:
 print('stale')
"""
    writers = [
        subprocess.Popen(
            [
                sys.executable,
                "-c",
                command,
                str(path),
                json.dumps(c),
                base["checkpoint"],
                base["head"],
            ],
            stdout=subprocess.PIPE,
            text=True,
        )
        for c in (BETTER, SLOWER)
    ]
    outcomes = [proc.communicate(timeout=60)[0].strip() for proc in writers]
    assert all(proc.returncode == 0 for proc in writers) and outcomes.count("stale") == 1
    current = api.resume(path, next(x for x in outcomes if x != "stale"))
    assert current["head"] != base["head"]
    with pytest.raises(DeclarationConflict):
        propose(path, base, {**BASE, "kp": 160})
    with pytest.raises(ValueError):
        propose(path, current, BASE)
    final = run(path, current, current["accepted"])
    assert final["head"] == current["head"] and final["confirmation"] == "supported"
    assert final["stages"][-1]["artifacts"]["parent"] == BASE


@pytest.mark.parametrize("session", [False, True])
def test_changed_environment_requires_new_assessment(tmp_path, plant, monkeypatch, session):
    path = tmp_path / "c"
    if session:
        path = api.CampaignSession(path)
    key = propose(path, create(path), BASE)
    binding = slider_native.bindings()
    binding["source"]["orchestrator"] = "a" * 64
    monkeypatch.setattr(slider_native, "bindings", lambda: binding)
    with pytest.raises(ValueError, match="runtime or producer"):
        api.resume(path, key)
    assert api.inspect_campaign(path)["active"]["attempts"] == []


def test_resigned_archive_cannot_redefine_a_vote(tmp_path, plant):
    path = tmp_path / "campaign"
    base = run(path, create(path), BASE)
    final = run(path, base, {**BASE, "kp": 180, "kd": 5})
    assert final["stages"][-1]["status"] == "rejected" and final["head"] == base["head"]
    out = tmp_path / "old.zip"
    api.export_campaign(path, out, expected_checkpoint=final["checkpoint"])
    index, files, _ = _read_bundle(out, schema=reader.BUNDLE, identity_field="campaign_sha256")
    name = max(n for n in files if n.startswith("evidence/"))
    obj = json.loads(files[name])
    obj["data"].update(advance=True, status="supported")
    files[name] = canonical_bytes(obj) + b"\n"
    index["files"][name] = {"sha256": _sha(files[name]), "bytes": len(files[name])}
    forged = tmp_path / "new.zip"
    forged.write_bytes(_pack({"bundle.json": canonical_bytes(index) + b"\n", **files}))
    with pytest.raises(ValueError, match="disagrees"):
        reader.review_campaign(forged, expected_checkpoint=digest(obj))
    receipts = api._receipts(path)
    with pytest.raises(ValueError):
        reader.replay({k: v for k, v in receipts.items() if k != "0015.json"})
    # An internally valid older prefix still fails a later checkpoint.
    for k in sorted(receipts)[15:]:
        (path / "receipts" / k).unlink()
    assert api.inspect_campaign(path)["checkpoint"] == base["checkpoint"]
    with pytest.raises(ValueError, match="ancestry"):
        api.inspect_campaign(path, since=final["checkpoint"])

"""Data-only review from a frozen archive on the base profile."""

import json
from pathlib import Path

import pytest

from nisayon.engine.io import digest
from nisayon.engine.succession_review import BUNDLE, Ledger, review_campaign
from nisayon.qualification.bundle import _read_bundle

ROOT = Path(__file__).resolve().parents[2] / "docs/experiments/results/succession-2026-12-13"
ARCHIVE = ROOT / "study/live.nisayon.zip"
TIP = "15ebcc1e10006459ae1a809b9923aa067414cd451a40265bc3e498c27580276f"


@pytest.fixture(scope="module")
def files():
    return _read_bundle(ARCHIVE, schema=BUNDLE, identity_field="campaign_sha256")[1]


def item(files, number):
    return json.loads(files[f"evidence/{number:04d}.json"])


def prefix(files, last):
    ledger = Ledger(item(files, 0))
    for index in range(1, last + 1):
        ledger.consume(item(files, index))
    return ledger


def test_pinned_drift_and_recovery():
    report = review_campaign(ARCHIVE, expected_checkpoint=TIP)
    base, first, second, drift, harm, gap, terminal = report["stages"]
    assert [s["advance"] for s in report["stages"]] == [
        True,
        True,
        True,
        False,
        False,
        False,
        False,
    ]
    assert first["parent_receipt"] == base["receipt"]
    assert second["parent_receipt"] == first["receipt"]
    assert terminal["artifacts"]["parent"] == first["artifacts"]["candidate"]
    assert drift["head"] == harm["head"] == gap["head"] == terminal["head"] == second["receipt"]
    assert gap["status"] == "unresolved" and report["confirmation"] == "supported"
    assert sum(len(s["trials"]) for s in report["stages"]) == 63
    assert sum(len(s["attempts"]) for s in report["stages"]) == 64
    assert sum(t["metrics"] is None for t in gap["trials"]) == 1
    lost, repeat = second["attempts"][1:3]
    assert lost["cost"] is None and lost["slot"] == repeat["slot"] and repeat["attempt"] == 2
    for offset in (0, 3, 6):
        root, parent, trial = [t["metrics"] for t in drift["trials"][offset : offset + 3]]
        assert trial["error_m"] < parent["error_m"]
        assert trial["peak_m_s"] - parent["peak_m_s"] < 0.14 < trial["peak_m_s"] - root["peak_m_s"]
    assert len(drift["failures"]) == 3 and len(harm["failures"]) == 6


@pytest.mark.parametrize(
    "mutation", ["rule", "scoring", "runtime", "reservation", "order", "allowance", "model"]
)
def test_root_changes_refused(files, mutation):
    root = item(files, 0)
    plan = root["plan"]
    if mutation == "rule":
        plan["rule"]["overshoot_um"] = 50000
    elif mutation == "scoring":
        plan["bindings"]["evaluator"] = "1" * 64
    elif mutation == "runtime":
        plan["bindings"]["runtime"]["packages"]["mujoco"] = "0"
    elif mutation == "reservation":
        root["reservations"]["records"].popitem()
    elif mutation == "order":
        plan["panels"][1].reverse()
    elif mutation == "allowance":
        plan["terms"]["inference"] = "resample"
    else:
        plan["bindings"]["xml"] = "0" * 64
    with pytest.raises(ValueError):
        Ledger(root)


def test_out_of_order_and_old_evidence_cannot_be_relabelled(files):
    ledger = prefix(files, 1)
    order = item(files, 2)
    order["data"]["slot"] = 1
    with pytest.raises(ValueError, match="assignment"):
        ledger.consume(order)
    ledger = prefix(files, 22)
    stale = item(files, 3)
    stale.update(previous=ledger.tip, sequence=23)
    with pytest.raises(ValueError, match="unbound"):
        ledger.consume(stale)
    changed = item(files, 23)
    changed["data"]["trace"]["rows"][-1][-1] += 1e-9
    ledger.consume(changed)
    # Within the force tolerance but inconsistent with a deterministic restoration.
    assert ledger.trials[0]["status"] == "complete"
    # Rebind the remaining attempts legitimately to this altered prefix.
    for i in range(24, 40):
        event = item(files, i)
        event["previous"] = ledger.tip
        if event["kind"] == "result":
            event["data"]["start"] = ledger.tip
        ledger.consume(event)
    assert ledger.decision()["status"] == "invalid"


def test_omitting_enrollment_or_choosing_a_different_retry(files):
    ledger = prefix(files, 44)
    assert ledger.pending["slot"] == 1
    event = item(files, 45)
    assert event["data"]["status"] == "interrupted"
    ledger.consume(event)
    retry = item(files, 46)
    retry["data"]["attempt"] = 1
    with pytest.raises(ValueError, match="assignment"):
        ledger.consume(retry)
    ledger.consume(item(files, 46))
    ledger.consume(
        {
            "sequence": 47,
            "previous": ledger.tip,
            "kind": "result",
            "data": {"start": ledger.tip, "trace": None, "cost": None, "status": "interrupted"},
        }
    )
    assert ledger.assignment()["slot"] == 2 and ledger.trials[-1]["metrics"] is None
    assert ledger.head == digest(item(files, 40))
    with pytest.raises(ValueError):
        ledger.consume(item(files, 63))


def test_installation_archive():
    record = ROOT / "verification"
    case = json.loads((record / "portable.json").read_bytes())["cases"][0]
    report = review_campaign(
        record / "installed/smoke.nisayon.zip", expected_checkpoint=case["checkpoint"]
    )
    assert report["confirmation"] == "supported" and report["accepted"]["kp"] == 140

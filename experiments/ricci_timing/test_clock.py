"""Failure controls for the measured delivery path and its simulator-free reader."""

from copy import deepcopy

import pytest

from .audit import audit
from .contract import PERIOD, proposal
from .pace_review import INDEX as WAITS
from .pace_review import compare
from .pins import TRANSFER
from .review import RECORDS, checked, measured, metadata, pair, reference
from .transfer_review import ORDER, decision
from .transfer_review import review as fresh
from .wake import compare as waits


@pytest.fixture(scope="module")
def index():
    return metadata()


@pytest.fixture(scope="module")
def before(index):
    return measured(index, 2)


def test_matched_intervention(index, before):
    after = measured(index, 3)
    contrasts = pair(before, after)
    assert contrasts == {
        "matched": True,
        "first_difference": {
            "issued": 225,
            "applied": 226,
            "drive": 226,
            "physics": 226,
            "sensor": 227,
        },
    }
    assert audit(before, index["paced"], 2)["verdict"]["outcome"] == "unresolved"
    timing = audit(after, index["paced"], 3)
    assert timing["window"] == ["accepted", "busy"] * 3
    assert timing["verdict"]["outcome"] == "supported"
    after["events"][225]["job"]["reply"]["torque"][0] += 1
    assert pair(before, after) == {"matched": False}


@pytest.mark.parametrize(
    "field",
    [
        "identity",
        "reordered",
        "sensor",
        "fallback",
        "application",
        "missing",
        "available",
        "clock",
        "selected",
        "backup",
        "hold",
        "admission",
        "issue",
        "extra",
        "command",
    ],
)
def test_fail_closed(index, before, field):
    damaged = deepcopy(before)
    rows = damaged["events"]
    current, skipped = rows[225:227]
    slot = current["job"]
    if field == "identity":
        damaged["spec"]["trial"] = 3
    elif field == "reordered":
        rows[31], rows[32] = rows[32], rows[31]
    elif field == "sensor":
        current["sensor"] = "f" * 64
    elif field == "fallback":
        skipped["velocity"][0] += 0.01
    elif field == "application":
        skipped["applied"] = current["applied"]
    elif field == "missing":
        current["job"] = None
    elif field == "available":
        skipped["job"] = slot
    elif field == "clock":
        slot["ready"] = slot["received"]
    elif field == "selected":
        current["selected"] = current["woke"]
    elif field == "backup":
        skipped["issued"]["torque"][0] += 0.01
    elif field == "hold":
        slot["reply"]["sent"] = slot["reply"]["returned"]
    elif field == "admission":
        slot["reply"]["accept"] = 1
    elif field == "issue":
        current["issued"]["release"] = True
    elif field == "extra":
        slot["sender_report"] = "ready"
    elif field == "command":
        damaged["trace"]["hashes"]["actions"] = "0" * 64
    with pytest.raises(ValueError):
        audit(damaged, index["paced"], 2)


def test_proposal_refuses_bad_output(before):
    message = deepcopy(before["events"][225]["job"]["reply"])
    for change in [
        {"tick": 224},
        {"key": "0" * 64},
        {"accept": False, "release": True},
        {"torque": [0] * 28},
        {"torque": [1e6] * 29},
        {"torque": [float("nan")] * 29},
    ]:
        with pytest.raises(ValueError):
            proposal({**message, **change}, message["key"], 225)


def test_deadline_is_inclusive(before):
    pytest.importorskip("mujoco")
    from .channel import Receiver

    receiver = Receiver(None, None, before["initial"])
    slot = {"reply": {"tick": 0}, "validated": PERIOD}
    assert receiver.select(slot, 0) == slot["reply"]
    assert receiver.select({**slot, "validated": PERIOD + 1}, 0) is None
    assert receiver.select(None, 0) is None
    assert receiver.select({}, 0) is None


def test_reference_and_clocks(index):
    from .review import WAKE_PIN

    assert reference(index)["B"]["verdict"]["ticks"] == 228
    sample = checked(RECORDS / "wake.json", WAKE_PIN)
    assert all(r["n"] == 128 for r in waits(sample).values())
    sample["samples"][0][3] = sample["samples"][0][2] - 1
    with pytest.raises(ValueError):
        waits(sample)
    with pytest.raises(ValueError):
        checked(RECORDS / "wake.json", "0" * 64)


def test_both_orders():
    result = compare(RECORDS / "waits", WAITS)
    assert result["lower_median_and_p99_with_completion"] == ["staged"]
    assert [r["ticks"] for r in result["trials"]] == [800] * 6


def test_faster_can_still_fail():
    result = fresh(RECORDS / "transfer", TRANSFER)
    assert result["lower_in_block"] == [True] * 3
    assert not result["timing_criterion_met"]
    assert result["trials"][1]["outcome"] == "unresolved"


def test_tie_does_not_win():
    rows = [
        {"method": m, "latch_lag_ns": {"median": 1, "p99": 1}, "outcome": "supported"}
        for m in ORDER
    ]
    assert not decision(rows)["timing_criterion_met"]
    for r in rows:
        if r["method"] == "staged":
            r["latch_lag_ns"] = {"median": 0, "p99": 0}
    assert decision(rows)["timing_criterion_met"]
    rows[0]["outcome"] = "unresolved"
    assert not decision(rows)["timing_criterion_met"]

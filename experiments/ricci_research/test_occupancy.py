"""The blocked worker has no observation update, no pending proposal and no second job."""

import pytest

from nisayon.engine.io import decode_json

from .occupancy import _execute
from .review import load
from .worker_review import audit, records, review_worker
from .world import World


def test_comparison():
    result = review_worker()
    assert result["completed"] == [[225, 228], [227, 228], [227, 230]]
    assert result["lost"] == [[226, 228], [226, 229], [227, 229]]
    assert result["gained"] == []
    assert len(result["suffixes"]) == 23
    missed = next(r for r in result["suffixes"] if r["reserved"] == [226, 228])
    assert missed == {"reserved": [226, 228], "started": [], "jobs": 2, "skips": 1, "refusals": 3}


def test_busy_cannot_issue_or_advance_filter():
    root = World("deadline").advance(225)
    boundary = root.checkpoint()
    world = root.fork()
    worker = world._session._policy
    row = _execute(world, [226, 228])
    assert [event["state"] for event in row["events"]] == ["discard", "busy", "discard"]
    assert worker.last_tick == 2268
    expected = next(r for r in records()["rows"] if r["reserved"] == [226, 228])
    assert row == {k: v for k, v in expected.items() if k != "wall_s"}
    assert root.checkpoint() == boundary


@pytest.mark.parametrize(
    "field",
    [
        "source",
        "worker_sensor",
        "duration_ns",
        "state",
        "refusals",
        "termination",
        "control",
        "repeat",
        "assignment",
    ],
)
def test_reject_broken_receipt(field):
    packet = records()
    row = packet["rows"][0]
    busy = row["events"][1]
    if field == "termination":
        row["outcome"]["completed"] = True
    elif field == "control":
        packet["rows"][-1]["motion_sha256"] = "0" * 64
    elif field == "repeat":
        packet["fresh"][0]["reserved"] = [227, 230]
    elif field == "assignment":
        packet["rows"].pop(2)
    else:
        busy[field] = {
            "source": 226,
            "worker_sensor": busy["sensor"],
            "duration_ns": 1,
            "state": "ready",
            "refusals": 1,
        }[field]
    with pytest.raises(ValueError):
        audit(packet, decode_json(load()["recovery.json"]))

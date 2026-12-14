"""Reject infeasible evidence even after rebuilding the transport checksums."""

import gzip

import pytest

from examples.qualification.actuator_receipt import availability, review
from nisayon.engine.io import canonical_bytes, decode_json
from nisayon.qualification.bundle import _pack, _read_bundle, _sha

RESULT = "evidence/00.result.json.gz"


@pytest.fixture(scope="module")
def outage():
    path = review.FOLDER / "outage.nisayon.zip"
    index, payload, pin = _read_bundle(path, schema=review.SCHEMA)
    assert pin == review.OUTAGE_PIN
    return index, payload


def test_raw_outage_reconstructs_availability_and_task_separately():
    report = review.read(review.FOLDER / "outage.nisayon.zip", review.OUTAGE_PIN)
    result = review.summarize(report)
    assert result["task"] == "unresolved" and result["ticks"] == 532
    assert result["missed_edges"] == {
        "inline": [],
        "serial": [530, 531],
        "serial_seen": [529, 530, 531],
        "separate": [],
        "separate_seen": [],
    }
    assert result["stale_velocity_changed_axes"] == [29, 29]
    assert result["profile"]["calls"] == 529
    assert result["profile"]["last"]["release"] == 529
    assert result["confirmation"] == "not_opened"


@pytest.mark.parametrize("extra, missed", [(0, []), (1, [531])])
def test_absolute_edge_charges_late_sensor_arrival(outage, extra, missed):
    _, payload = outage
    record = decode_json(gzip.decompress(payload[RESULT]))
    request = decode_json(payload["evidence/00.start.json"])
    spec = decode_json(payload["evidence/plan.json"])
    _, frame = availability.design(spec["bindings"], spec["run_id"])
    anchor = record["rows"][1]["serial"]["header"]["start"]
    slot = record["rows"][-1]["separate"]
    edge = anchor + 3 * spec["period_ns"]
    assert slot["header"]["start"] > edge - spec["period_ns"]
    slot["receipt"].update(prepared=edge + extra, respond=edge + extra)
    slot["seen"] = edge + extra + 1
    result = availability._window(request, record, frame)
    assert result["missed_edges"]["separate"] == missed
    assert result["missed_edges"]["separate_seen"] == [531]


@pytest.mark.parametrize(
    "fault,message",
    [
        ("unchanged", None),
        ("stale", "wrong live input"),
        ("clock", "integer outside contract"),
        ("command", "changed proposal"),
        ("peer", "distinct processes required"),
        ("omission", "incomplete outage"),
        ("deadline", "integer outside contract"),
        ("cpu", "integer outside contract"),
        ("verdict", "assessment differs from recomputation"),
    ],
)
def test_rehashed_outage_still_checks_semantics(outage, tmp_path, fault, message):
    index, source = outage
    payload = dict(source)
    record = decode_json(gzip.decompress(payload[RESULT]))
    rows = record["rows"]
    if fault == "stale":
        for channel in ("serial", "separate"):
            rows[2][channel]["header"]["velocity"] = rows[1][channel]["header"]["velocity"]
    elif fault == "clock":
        rows[2]["serial"]["receipt"]["prepared"] = rows[2]["ready"]
    elif fault == "command":
        rows[1]["serial"]["proposal"]["torque"][0] = 0.0
    elif fault == "peer":
        next(iter(record["peers"].values()))["pid"] = record["sender"]
    elif fault == "omission":
        rows.pop()
    elif fault == "deadline":
        record["rows"][1]["serial"]["submitted"] = record["rows"][1]["ready"]
    elif fault == "cpu":
        record["spans"][-1][3] += 100_000_000
    elif fault == "verdict":
        saved = decode_json(payload["assessment.json"])
        saved["trials"][0]["task"]["outcome"] = "supported"
        payload["assessment.json"] = canonical_bytes(saved)
    payload[RESULT] = gzip.compress(canonical_bytes(record), mtime=0)
    index = {
        **index,
        "files": {k: {"bytes": len(v), "sha256": _sha(v)} for k, v in payload.items()},
    }
    data = _pack({"bundle.json": canonical_bytes(index), **payload})
    target = tmp_path / "candidate.nisayon.zip"
    target.write_bytes(data)
    if message is None:
        assert review.read(target, _sha(data))["trials"][0]["task"]["outcome"] == "unresolved"
    else:
        with pytest.raises(ValueError, match=message):
            review.read(target, _sha(data))


def test_reviewer_pairs_two_distinct_captures(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["review", "--outage", "--full"])
    assert review.main() == 0
    first, second = decode_json(capsys.readouterr().out.encode())
    assert first["plan"]["run_id"] != second["plan"]["run_id"]
    a, b = first["trials"][0], second["trials"][0]
    assert a["hashes"] == b["hashes"]
    assert a["outage"]["missed_edges"] == b["outage"]["missed_edges"]
    assert a["profile"]["last"] != b["profile"]["last"]

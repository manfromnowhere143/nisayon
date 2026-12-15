"""Causal order, reference frames and refusal paths under the original receiver."""

import numpy as np
import pytest

from nisayon.engine.io import digest

from ..ricci_timing.review import checked
from . import audit, figure, mechanism, pins, trace
from .cases import DATA, HERE


def test_ankle_wrench_changes_origin_and_axes():
    # The ankle x-axis points along world y. Two opposite forces form a couple.
    axes = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]])
    origin = np.array([2, 3, 4])
    xyz = origin + np.array([[0, 1, 0], [0, -1, 0], [0, 0, 0]])
    forces = np.array([[0, 0, 4], [0, 0, -4], [-2, 3, 5]])
    assert trace.local_wrench(xyz, forces, origin, axes) == [3, 2, 5, 0, -8, 0]


def aligned():
    command = dict(accept=True, torque=[1])
    obs = dict(tick=18, acquired_s=0.036, delivered_s=0.04, valid=[True] * 4)
    return [
        dict(sensor=None, prediction=[1], selected=command, proposal=[1]),
        dict(sensor=None, applied=digest(command)),
        dict(sensor=obs),
    ]


def test_sample_is_not_a_response_to_the_current_or_previous_proposal():
    rows = aligned()
    trace.align(rows)
    assert [r["compares_to"] for r in rows] == [None, None, 0]
    rows[1]["applied"] = "different"
    with pytest.raises(ValueError, match="wrong applied"):
        trace.align(rows)


@pytest.mark.parametrize("why", ["no_qp", "fallback", "changed", "bad_wrench"])
def test_no_force_comparison_with_unexecuted_prediction(why):
    rows = aligned()
    if why == "no_qp":
        rows[0]["prediction"] = None
    elif why == "fallback":
        rows[0]["selected"]["accept"] = False
    elif why == "changed":
        rows[0]["proposal"] = [3]
    else:
        rows[2]["sensor"]["valid"][2] = False
    trace.align(rows)
    assert rows[2]["compares_to"] is None


@pytest.mark.parametrize("field", ["acquired_s", "delivered_s"])
def test_changed_sensor_phase_fails_closed(field):
    rows = aligned()
    rows[-1]["sensor"][field] += 0.002
    with pytest.raises(ValueError):
        trace.align(rows)


def test_rejected_job_cannot_claim_foot_response():
    index = checked(DATA / "trace/index.json", pins.TRACE)
    entry = next(t for t in index["trials"] if t["name"] == "5D-1")
    raw = checked(DATA / "trace/5D-1.json.gz", entry["sha"])
    raw["rows"][33]["compares_to"] = 31
    with pytest.raises(ValueError, match="unapplied prediction"):
        mechanism.check_rows(raw["rows"], raw["initial"], [31])


def test_attribution_needs_same_history_sensor_estimate_and_primal():
    h = [["sensor", "old", "drive"], ["next", "old", "new"]]
    k = [h[0], ["next", "changed", "new"]]
    d = {1: dict(estimate="same", before="primal")}
    at = dict(tick=1)
    assert audit.join((h, d), (k, d), at)
    for field in d[1]:
        assert not audit.join((h, d), (k, {1: d[1] | {field: "other"}}), at)
    assert not audit.join((h, d), (k, {}), at)
    k[1][0] = "different"
    assert not audit.join((h, d), (k, d), at)


def test_late_or_final_issue_does_not_count_as_rescue():
    base = dict(rule="original", measured=dict(outcome="rejected", violations=["fall"]))
    stop = dict(tick=1, applied_age=None)
    changed = dict(rule="simple", measured=dict(outcome="supported"), request=stop, effective=stop)
    base.update(request=None, effective=None)
    diags = {1: dict(estimate="e", before="p")}
    states = {
        "original": ([["s"] * 5, ["s"] * 5], diags),
        "simple": ([["s"] * 5, ["s", "new", "s", "s", "s"]], diags),
    }
    audit.pairing([base, changed], states)
    assert changed["matched_request"] and not changed["rescued"]


def test_credited_replays_and_unresolved_controls():
    saved = checked(DATA / "development.json", pins.DEVELOPMENT)
    rows = saved["trials"]
    assert audit.gate(rows) == saved["decision"]
    assert all(r["same_fixed_history"] for r in rows[:6])
    assert rows[1]["history"] == rows[2]["history"]
    assert rows[3]["history"] == rows[4]["history"]
    assert all(r["measured"]["outcome"] == "unresolved" for r in rows[6:])
    assert not saved["decision"]["proceed"]
    with pytest.raises(ValueError, match="incomplete"):
        audit.gate(rows[:-1])


def test_readback_rejects_a_changed_record(tmp_path):
    original = DATA / "development.json"
    path = tmp_path / "copy.json"
    path.write_bytes(original.read_bytes() + b" ")
    with pytest.raises(ValueError, match="wrong digest"):
        checked(path, pins.DEVELOPMENT)


def test_first_different_contact_is_later_in_block_seven():
    values = list(figure.pairs())
    assert [j - t for _, t, j, _ in values] == [2, 2, 7]
    assert [pair[0][1] for _, _, _, pair in values] == [True, True, False]
    assert (HERE / "load.svg").read_bytes() == figure.chart()

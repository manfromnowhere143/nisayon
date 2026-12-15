"""Refuse damaged operator records and keep the retrospective comparisons separate."""

from collections import Counter
from xml.etree import ElementTree

import pytest

from ..ricci_timing.review import checked
from . import contrast, review, sharing
from .terminal import terminal

DATA = sharing.HERE / "evidence"


def observed():
    report = checked(DATA / "diagnosis.json", sharing.DIAGNOSIS)
    index = checked(DATA / "diagnosis/index.json", report["index"])
    trial = 1
    return checked(DATA / f"diagnosis/{trial:02}.json.gz", index["trials"][trial])


def test_no_spans_can_vanish_or_change_roles():
    packet = observed()
    spec = packet["record"]["spec"]
    assert set(review.check_spans(packet, spec)) == {"driver", "worker", "receiver"}
    saved = packet["spans"].pop()
    with pytest.raises(ValueError, match="lost span"):
        review.check_spans(packet, spec)
    saved[0] = "driver"
    packet["spans"].append(saved)
    with pytest.raises(ValueError, match="duplicate span"):
        review.check_spans(packet, spec)


def test_probe_truth_only_reaches_the_scorer():
    packet = observed()
    spec = packet["record"]["spec"]
    before = review.observations(packet, spec)
    packet["probes"].clear()
    after = review.observations(packet, spec)
    assert before == after
    with pytest.raises(ValueError, match="missing injection"):
        review.verify_probes(packet, spec)
    assert all(
        set(r["sample"]) == {"prepare", "queue", "dispatch", "elapsed", "delivery", "cpu"}
        for r in before
    )


def test_rejects_invented_application():
    packet = observed()
    packet["record"]["events"][99]["applied"] = "0" * 64
    with pytest.raises(ValueError, match="delayed application"):
        review.inspect(packet, packet["record"]["spec"], False)


def test_exploratory_comparator_and_illustration():
    calls = contrast.calls()
    assert len(calls) == 16
    assert contrast.nearest(calls) == [(1, 718), (2, 663), (2, 696)]
    drawing = contrast.chart(calls)
    assert (sharing.HERE / "clocks.svg").read_bytes() == drawing
    assert ElementTree.fromstring(drawing).findtext("{*}desc")


def test_signature_can_appear_too_late_to_explain_the_loss():
    records = terminal()
    assert len(records) == 24
    assert Counter(r[2] for r in records) == {
        "queue": 7,
        "driver": 3,
        "before entry": 1,
        "during call": 12,
        "after return": 1,
    }
    assert (14, 618, "before entry", "wait") in records


def test_published_records_and_arithmetic():
    from . import check, study

    data = check.check()
    assert all(record["decision"] is None for record in data.values())
    assert (
        study.decision(data["diagnosis"]["probes"])
        == checked(DATA / "diagnosis.json", sharing.DIAGNOSIS)["decision"]
    )
    trials = data["confirmation"]["trials"]
    assert (
        sharing.decide(trials)
        == checked(DATA / "confirmation.json", check.FRESH_REPORT)["decision"]
    )
    for arrival in (3, 6, 9, 12):
        prefixes = {row["prefix"] for row in trials[arrival : arrival + 3]}
        assert len(prefixes) == 1 and None not in prefixes


def test_intervention_cannot_change_sensors_before_application():
    from .sensitivity import verify_edge

    older = [[0] * 5 for _ in range(5)]
    newer = [x.copy() for x in older]
    newer[1][1] = newer[2][2] = 1
    verify_edge(older, newer, 1)
    newer[1][0] = 1
    with pytest.raises(ValueError, match="changed past"):
        verify_edge(older, newer, 1)
    newer[1][0] = 0
    newer[1][2] = 1
    with pytest.raises(ValueError, match="application delay"):
        verify_edge(older, newer, 1)


def test_constraint_check_uses_original_binary_values_and_both_bounds():
    from .constraints import worst

    # Float summation in this order loses the middle term.
    rows = {
        "matrix": [[2.0**53, 1.0, -(2.0**53)], [1.0, 0.0, 0.0]],
        "lower": [None, 0.5],
        "upper": [0.0, None],
        "tolerance": [0.5, 0.25],
    }
    assert worst(rows, [1.0, 1.0, 1.0]) == (0, 2)
    assert worst(rows, [0.0, 0.0, 0.0]) == (1, 2)
    assert worst(rows, [1.0, 0.5, 1.0]) == (0, 1)
    with pytest.raises(ValueError):
        worst(rows, [1.0, 0.5])


def test_solver_status_cannot_substitute_for_a_checked_witness():
    from . import check, constraints

    data = checked(DATA / "constraints.json.gz", check.CONSTRAINTS)
    key = data["trial"]["10"]["379"]
    item = data["problems"][key]
    item["witness"] = item["rows"]["candidate"]
    with pytest.raises(ValueError, match="unsupported distinction"):
        constraints.review(data)

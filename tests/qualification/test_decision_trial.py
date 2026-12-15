"""Mathematical controls only. The forms below contain no participants or owner evidence."""

import json
from copy import deepcopy

import pytest

from examples.qualification.decision_review import trial
from nisayon.engine.io import digest


def plan(baseline="direct"):
    arms = (baseline, "receipt")
    return {
        "kind": "demonstration",
        "baseline": baseline,
        "design": digest("example design"),
        "screening": digest("example criteria"),
        "guides": {arm: digest(arm) for arm in arms},
        "pairs": [[f"example{i:02d}a", f"example{i:02d}b"] for i in range(12)],
        "cases": [
            {
                "id": f"sample{i:02d}",
                "family": f"family{i:02d}",
                "delivery": {
                    arm: {
                        "manifest": digest(["files", i]),
                        "packet": digest(i),
                        "supplied_pin": digest(i),
                    }
                    for arm in arms
                },
                "expected": key,
                "passing_investigation": i == 1,
            }
            for i, key in enumerate(trial.LABELS * 2)
        ],
    }


@pytest.fixture
def setup():
    p = plan()
    draw = trial.allocate(p, trial.validate(p))
    forms = trial.worksheets(p, draw)
    answers = {case["id"]: case["expected"] for case in p["cases"]}
    for a, b in p["pairs"]:
        assert forms[a]["guide"] != forms[b]["guide"]
        assert forms[a]["items"] == forms[b]["items"]
        assert all(word not in json.dumps(forms[a]) for word in (b, "family", "expected", "adopt"))
    for form in forms.values():
        for item in form["items"]:
            item["first"] = dict(
                answer=answers[item["id"]],
                elapsed_ms=80,
                wrong_reader_attempts=0,
                verified_ms=None,
                log=digest(item["id"]),
                approve_deployment=False,
                assisted=False,
            )
    return p, draw, digest(draw), forms


def firsts(forms, arm, case):
    return [
        item["first"]
        for f in forms.values()
        if f["guide"] == digest(arm)
        for item in f["items"]
        if item["id"] == case
    ]


def test_exact_assignment_unit_is_a_pair(setup):
    assert trial.score(*setup)["sharp_null_tail"] == [4096, 4096]
    for row in firsts(setup[-1], "direct", "sample00"):
        row.update(answer="timeout", elapsed_ms=600_000)
    report = trial.score(*setup)
    assert report["kind"] == "demonstration"
    assert report["meets_fixed_pilot_rule"]
    assert report["extra_correct"] == 12
    assert report["arms"]["direct"]["timeouts"] == 12
    assert report["sharp_null_tail"] == [1, 4096]
    # One reversed pair gives a tail of 1 + 12 assignments and misses the effect floor.
    firsts(setup[-1], "direct", "sample00")[0].update(answer="adopt", elapsed_ms=90)
    firsts(setup[-1], "receipt", "sample00")[0].update(answer="reject")
    report = trial.score(*setup)
    assert report["extra_correct"] == 10 and report["sharp_null_tail"] == [13, 4096]
    assert not report["meets_fixed_pilot_rule"]


@pytest.mark.parametrize("error", [dict(approve_deployment=True), dict(answer="adopt")])
def test_even_an_assisted_false_approval_vetoes_a_large_gain(setup, error):
    for case in ("sample00", "sample03"):
        for row in firsts(setup[-1], "direct", case):
            row["assisted"] = True
    firsts(setup[-1], "receipt", "sample01")[0].update(assisted=True, **error)
    result = trial.score(*setup)
    assert result["arms"]["receipt"]["false_approvals"] == 1
    assert result["extra_correct"] == 23
    assert not result["meets_fixed_pilot_rule"]


def test_missing_review_is_no_test(setup):
    setup[-1].pop("example00a")
    result = trial.score(*setup)
    assert result["status"] == "incomplete" and len(result["missing"]) == 8
    assert "sharp_null_tail" not in result and "meets_fixed_pilot_rule" not in result


@pytest.mark.parametrize(
    "bad", ["key", "draw", "order", "guide", "deadline", "origin", "duplicate", "stage", "pin"]
)
def test_frozen_assignment_and_record(setup, bad):
    p, draw, pin, answers = deepcopy(setup)
    f = answers["example00a"]
    if bad == "key":
        p["cases"][0]["expected"] = "reject"
    if bad == "draw":
        draw["flips"][0] ^= 1
    if bad == "order":
        f["items"].reverse()
    if bad == "guide":
        f["guide"] = answers["example00b"]["guide"]
    if bad == "deadline":
        f["items"][0]["first"]["elapsed_ms"] = 600_000
    if bad == "origin":
        f["items"][0]["first"]["assisted"] = 0
    if bad == "duplicate":
        p["pairs"][1] = p["pairs"][0]
    if bad == "stage":
        p["cases"][1]["passing_investigation"] = False
    if bad == "pin":
        p["cases"][0]["delivery"]["direct"]["supplied_pin"] = digest("changed")
    with pytest.raises(ValueError):
        trial.score(p, draw, pin, answers)


def test_native_guide_and_distinct_equivalent_packets_never_become_direct():
    p = plan("native")
    for case in p["cases"]:
        packet = digest(["owner", case["id"]])
        case["delivery"]["native"] = dict(
            packet=packet, supplied_pin=packet, manifest=digest([packet])
        )
    draw = trial.allocate(p, trial.validate(p))
    forms = trial.worksheets(p, draw)
    for form in forms.values():
        arm = "native" if form["guide"] == digest("native") else "receipt"
        for item in form["items"]:
            case = next(c for c in p["cases"] if c["id"] == item["id"])
            assert item["pin"] == case["delivery"][arm]["packet"]
            item["first"] = dict(
                answer=case["expected"],
                approve_deployment=False,
                assisted=False,
                elapsed_ms=150,
                wrong_reader_attempts=1,
                verified_ms=128,
                log=digest(item),
            )
    result = trial.score(p, draw, digest(draw), forms)
    assert set(result["arms"]) == {"native", "receipt"}
    assert result["extra_correct"] == 0 and result["baseline"] == "native"
    assert result["arms"]["native"]["wrong_reader_attempts"] == 96
    assert not result["meets_fixed_pilot_rule"]


def test_direct_cannot_get_different_evidence_and_recovery_cannot_change_time(setup):
    p, draw, pin, answers = setup
    answers["example00a"]["items"][0]["first"]["verified_ms"] = 81
    with pytest.raises(ValueError, match="verification time"):
        trial.score(p, draw, pin, answers)
    p["cases"][0]["delivery"]["direct"]["manifest"] = digest("different")
    with pytest.raises(ValueError, match="evidence must match"):
        trial.validate(p)

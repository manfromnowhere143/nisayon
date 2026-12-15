"""Regression tests for the trial unit, missing evidence and worker accounting."""

from collections import Counter

import pytest

from ..ricci_timing.review import checked
from . import confirm, evaluate, panel, review


def synthetic():
    rows = []
    for i, (_, _, _, order) in enumerate(panel.BLOCKS):
        for arm in order:
            job = {
                "applied": arm != "A",
                "late": False,
                "tick": 9,
                "prefix": str(i),
                "qp": {"route": "fallback" if arm == "A" else "rescue"},
            }
            success = arm != "A" or i not in (2, 3)
            rows.append(
                {
                    "block": i,
                    "policy": arm,
                    "opportunities": [job],
                    "measured": {
                        "outcome": "supported" if success else "unresolved",
                        "violations": {},
                    },
                }
            )
    return rows


def find(rows, block, policy):
    return next(r for r in rows if r["policy"] == policy and r["block"] == block)


def test_order_and_preference_for_the_simpler_correction():
    rows = synthetic()
    for j in range(4):
        assert Counter(x["policy"] for x in rows[j::4]) == dict.fromkeys("ABCD", 2)
    decision = evaluate.decide(rows)
    assert decision["further_testing"] == "B"
    assert decision["pairs"]["BA"]["matched"] == [2, 3]
    assert decision["pairs"]["BA"]["difference"] == 0.25
    with pytest.raises(ValueError, match="invalid panel"):
        evaluate.decide(rows[1:])


@pytest.mark.parametrize(("key", "value"), [("prefix", "changed"), ("applied", False)])
def test_unmatched_or_unapplied_actions_cannot_advance_selectivity(key, value):
    rows = synthetic()
    find(rows, 2, "B")["opportunities"][0][key] = value
    assert evaluate.decide(rows)["further_testing"] == "D"
    find(rows, 0, "D")["measured"]["outcome"] = "unresolved"
    assert evaluate.decide(rows)["further_testing"] == "C"
    find(rows, 3, "A")["opportunities"][0]["late"] = True
    assert evaluate.decide(rows)["further_testing"] is None


def test_new_ordinary_stop_or_a_violation_blocks_advancement():
    rows = synthetic()
    for arm in "BC":
        find(rows, 4, arm)["measured"]["outcome"] = "unresolved"
    find(rows, 2, "D")["measured"]["violations"] = {"drift": True}
    assert evaluate.decide(rows)["further_testing"] is None


def test_unknown_or_duplicate_seeds_are_rejected():
    plan = checked(confirm.BASE / "development/index.json", confirm.DEVELOPMENT)["plan"]
    plan.update(phase="confirmation", sources=panel.sources(True), seeds=[2**31] * 8)
    with pytest.raises(ValueError, match="duplicate"):
        panel.validate(plan)
    plan["seeds"] = [*range(2**31, 2**31 + 7), panel.EXPOSED[1]]
    with pytest.raises(ValueError, match="exposed"):
        panel.validate(plan)


def measured():
    index = checked(confirm.BASE / "development/index.json", confirm.DEVELOPMENT)
    packet = checked(confirm.BASE / "development/02.json.gz", index["trials"][2])
    rec = packet["record"]
    job = next(j for j in packet["jobs"] if j[1]["qp"]["route"] == "rescue")
    diag, times, _ = job
    return diag, times, rec["origin"] + 20_000_000 * diag["tick"]


def test_rejected_timing_and_controller_substitutions():
    diag, times, target = measured()
    assert review.check_job("C", times, diag, target) == "rescue"
    with pytest.raises(ValueError, match="wrong solver"):
        review.check_job("B", times, diag, target)
    times["qp"]["marks"]["launch"] = 17_250_001
    with pytest.raises(ValueError, match="incorrect recovery"):
        review.check_job("C", times, diag, target)


def test_missing_qualification_or_stale_receipt_is_visible():
    diag, times, target = measured()
    times["qp"]["second"]["ratio"] = 1.00001
    with pytest.raises(ValueError, match="unqualified solution"):
        review.check_job("C", times, diag, target)
    diag, times, target = measured()
    times["qp"]["marks"]["returned"] = times["qp"]["marks"]["launch"] - 1
    with pytest.raises(ValueError, match="reversed"):
        review.check_job("C", times, diag, target)


def test_acknowledgment_cannot_rollback_a_qualified_primal():
    index = checked(confirm.BASE / "development/index.json", confirm.DEVELOPMENT)
    packet = checked(confirm.BASE / "development/02.json.gz", index["trials"][2])
    diag, times, _ = next(j for j in packet["jobs"] if j[1]["qp"]["route"] == "rescue")
    assert diag["after"] != diag["before"]
    diag["after"] = diag["before"]
    with pytest.raises(ValueError, match="wrong numerical treatment"):
        review.inspect(packet, packet["record"]["spec"], False)

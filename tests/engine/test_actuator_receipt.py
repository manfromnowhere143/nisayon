from dataclasses import replace
from itertools import product

import pytest

from nisayon.engine.actuator_receipt import Exchange, Receipt, Timing, review_receipts

KEY = "a" * 64


def job(tick, start, send, reply, validated):
    return Exchange("boot", tick, KEY, start, send, reply, Receipt("boot", tick, KEY, validated))


def test_same_late_reply_can_hide_either_decision():
    early = job(0, 0, 4, 23, 20)
    late = job(0, 0, 4, 23, 21)
    assert (
        review_receipts([early], 20)
        == review_receipts([late], 20)
        == (Timing(4, 23, "unresolved"),)
    )
    assert review_receipts([early], 20, shared_clock=True) == (Timing(20, 20, "within"),)
    assert review_receipts([late], 20, shared_clock=True) == (Timing(21, 21, "overdue"),)
    assert review_receipts([replace(late, sent_ns=21)], 20)[0].status == "overdue"


def test_unaligned_offset_suffix_can_disambiguate_without_retroactive_permission():
    first = job(0, 0, 4, 24, 90)
    last = job(2, 40, 43, 45, 115)
    assert review_receipts([first], 20, max_drift_ppb=0)[0].status == "unresolved"
    assert review_receipts([first, last], 20, max_drift_ppb=0)[0] == Timing(18, 20, "within")
    assert review_receipts([first, last], 20, max_drift_ppb=40_000_000)[0] == Timing(
        17, 21, "unresolved"
    )
    with pytest.raises(ValueError, match="inconsistent"):
        review_receipts([first, last], 20, shared_clock=True)


def test_complete_projection_against_integer_enumeration():
    # All 3,000 ordered three-exchange examples, including infeasible paths.
    choices = [(i, j) for i in range(4) for j in range(i, 4)]
    cases = 0
    for windows in product(choices, repeat=3):
        jobs = [
            job(i, 5 * i, 5 * i + a, 5 * i + b, 100 + 5 * i) for i, (a, b) in enumerate(windows)
        ]
        for ppb in (0, 199_999_999, 200_000_000):
            histories = [
                xs
                for xs in product(*(range(a, b + 1) for a, b in windows))
                if all(
                    abs(x - y) * 1_000_000_000 <= 5 * ppb for x, y in zip(xs, xs[1:], strict=False)
                )
            ]
            cases += 1
            if not histories:
                with pytest.raises(ValueError, match="inconsistent"):
                    review_receipts(jobs, 1, max_drift_ppb=ppb)
                continue
            result = review_receipts(jobs, 1, max_drift_ppb=ppb)
            for row, possibilities in zip(result, zip(*histories, strict=True), strict=True):
                expected = (
                    "within"
                    if all(x <= 1 for x in possibilities)
                    else "overdue"
                    if all(x > 1 for x in possibilities)
                    else "unresolved"
                )
                assert row == Timing(min(possibilities), max(possibilities), expected)
    assert cases == 3000


@pytest.mark.parametrize("missing", ["receipt", "reply_ns"])
def test_missing_is_unknown(missing):
    exchange = replace(job(0, 0, 4, 8, 7), **{missing: None})
    assert review_receipts([exchange], 20, shared_clock=True) == (Timing(None, None, "unresolved"),)


@pytest.mark.parametrize(
    "change",
    [
        {"epoch": "reset"},
        {"command_sha256": "b" * 64},
        {"tick": 1},
        {"tick": False},
        {"validated_ns": True},
    ],
)
def test_no_cross_epoch_or_command_substitution(change):
    exchange = job(0, 0, 4, 8, 7)
    with pytest.raises(ValueError):
        review_receipts([replace(exchange, receipt=replace(exchange.receipt, **change))], 20)


def test_no_clock_repair():
    first = job(0, 0, 4, 24, 90)
    second = job(1, 25, 31, 32, 95)
    for events in (
        [],
        [first, first],
        [first, second],
        [first, replace(second, release_ns=20)],
        [first, replace(second, epoch="other")],
        [first, job(1, 25, 31, 32, 89)],
    ):
        with pytest.raises(ValueError):
            review_receipts(events, 20, max_drift_ppb=0)
    for drift in (True, -1, 1_000_000_000):
        with pytest.raises(ValueError):
            review_receipts([first], 20, max_drift_ppb=drift)
    with pytest.raises(ValueError):
        review_receipts([first], 20, max_drift_ppb=0, shared_clock=True)

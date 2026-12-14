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


@pytest.fixture
def captured(monkeypatch):
    import gzip
    from pathlib import Path

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]))
    from examples.qualification.actuator_receipt.review import FOLDER, PINS, SCHEMA
    from nisayon.engine.io import decode_json
    from nisayon.qualification.bundle import _read_bundle

    _, payload, sha = _read_bundle(FOLDER / "smoke.nisayon.zip", schema=SCHEMA)
    assert sha == PINS["smoke"]
    return decode_json(payload["evidence/01.start.json"]), decode_json(
        gzip.decompress(payload["evidence/01.result.json.gz"])
    )


@pytest.mark.parametrize(
    "fault",
    [
        "receipt",
        "torque",
        "sender",
        "input",
        "busy",
        "duration",
        "fallback",
        "charge",
        "late",
        "session",
        "age",
        "order",
    ],
)
def test_rederive_native_decisions_even_after_rehash(captured, fault):
    from examples.qualification.actuator_receipt.audit import audit
    from nisayon.engine.io import digest

    request, result = captured
    rows = result["rows"]
    row = rows[332]
    event = result["trial"]["events"][332]
    job = row["job"]
    ack = row["ack"]
    if fault == "receipt":
        ack["tick"] = 331
    elif fault == "torque":
        job["proposal"]["torque"][0] += 0.01
        job["key"] = ack["command"] = digest(job["proposal"])
    elif fault == "sender":
        result["cost"]["sender"] = result["cost"]["receiver"]
    elif fault == "input":
        row["ingress"]["sensor"] = rows[331]["ingress"]["sensor"]
    elif fault == "busy":
        rows[333]["job"] = job
    elif fault == "duration":
        event["duration_ns"] = event["policy_ns"]
    elif fault == "fallback":
        rows[333]["ack"]["backup"][4] += 0.01
    elif fault == "charge":
        del rows[333]
    elif fault == "late":
        ack["validated"] = row["ingress"]["start"] + 20_000_001
    elif fault == "session":
        request["index"] = 0
    elif fault == "age":
        row["ingress"]["sample"][1] -= 2_000_000
    else:
        job["sent"] = ack["validated"] + 1
    with pytest.raises(ValueError):
        audit(request, result)


def test_actual_early_validation_does_not_free_sender(captured):
    from examples.qualification.actuator_receipt.audit import audit

    request, result = captured
    evidence = audit(request, result)
    assert evidence["skips"] == [333]
    assert evidence["retries"][0]["issued"]
    assert evidence["timing"]["bracket_unknown"] == [332]
    assert evidence["timing"]["bounded_unknown"] == []
    assert evidence["task"]["outcome"] == "supported"


def test_pinned_external_receipt(captured):
    from examples.qualification.actuator_receipt.review import FOLDER, read

    with pytest.raises(ValueError, match="external checkpoint"):
        read(FOLDER / "smoke.nisayon.zip", "0" * 64)


def test_only_prior_exchanges_may_resolve_current_window(captured):
    from examples.qualification.actuator_receipt.comparison import windows

    jobs = [job(0, 0, 2, 4, 90), job(1, 10, 13, 18, 100), job(2, 20, 22, 30, 110)]

    # The test uses the published 20 ms threshold, so scale these stamps.
    def rescale(item):
        return replace(
            item,
            release_ns=item.release_ns * 4_000_000,
            sent_ns=item.sent_ns * 4_000_000,
            reply_ns=item.reply_ns * 4_000_000,
            receipt=replace(
                item.receipt, validated_ns=(item.receipt.validated_ns - 87) * 4_000_000
            ),
        )

    report = windows(list(map(rescale, jobs)))
    assert [row["status"] for row in report["windows"]] == ["unresolved", "unresolved", "within"]


def test_complete_pinned_boundary_pair(captured):
    from examples.qualification.actuator_receipt.review import FOLDER, PINS, read

    frame = read(FOLDER / "boundary.nisayon.zip", PINS["boundary"])
    controls = frame["trials"]
    assert [r["task"]["outcome"] for r in controls] == [
        "unresolved",
        "unresolved",
        "supported",
        "supported",
    ]
    assert 531 in controls[1]["skips"] and 531 not in controls[2]["skips"]
    assert all(529 in r["discarded"] for r in controls[:3])

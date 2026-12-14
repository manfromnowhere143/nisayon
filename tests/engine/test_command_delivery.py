"""Exact slot controls and packet regressions. No device or native packages required."""

from itertools import product
from pathlib import Path

import pytest

from nisayon.engine.command_delivery import CommandClock, review_deliveries


@pytest.fixture(autouse=True)
def example_path(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]))


def test_worker_boundary_and_busy_skip():
    clock = CommandClock(20)
    events = []
    for i, (duration, expected) in enumerate(
        (
            (20, "ready"),
            (21, "discard"),
            (None, "busy"),
            (40, "discard"),
            (None, "busy"),
            (41, "discard"),
            (None, "busy"),
            (None, "busy"),
            (0, "ready"),
        )
    ):
        slot, clock = clock.advance(i, duration)
        assert slot == expected
        events.append((i, duration, i if slot == "ready" else None))
    assert review_deliveries(20, events) == [
        "ready",
        "discard",
        "busy",
        "discard",
        "busy",
        "discard",
        "busy",
        "busy",
        "ready",
    ]


def test_independent_exact_enumeration():
    for durations in product([0, 1, 2, 3, 4, 5], repeat=4):
        trace = []
        clock = CommandClock(2)
        expected = []
        for d in durations:
            while not clock.available:
                trace.append((len(trace), None, None))
                state, clock = clock.advance(len(trace) - 1, None)
                expected.append(state)
            trace.append((len(trace), d, None))
            state, clock = clock.advance(len(trace) - 1, d)
            expected.append(state)
        assert review_deliveries(2, trace) == expected


@pytest.mark.parametrize(
    "events",
    [
        [(0, 21, 0)],
        [(0, 21, None), (1, None, 0)],
        [(0, 21, None), (1, 10, None)],
        [(0, 19, 0), (1, 18, 0)],
        [(0, 20, None), (2, 12, 2)],
        [(0, None, None)],
        [(0, True, 0)],
        [(0, -1, 0)],
        [(0, 2.0, None)],
    ],
)
def test_expired_or_fictitious_worker(events):
    with pytest.raises(ValueError):
        review_deliveries(20, events)


def test_writer_refuses_gaps_and_overlap():
    clock = CommandClock(2)
    with pytest.raises(ValueError):
        clock.advance(1, 0)
    with pytest.raises(ValueError):
        clock.advance(0, None)
    _, busy = clock.advance(0, 3)
    with pytest.raises(ValueError):
        busy.advance(1, 1)


def test_blackout_prediction_counts_releases_not_completed_jobs():
    from examples.qualification.command_delivery.window import predict, slots_lost

    assert [slots_lost(20, d) for d in [0, 19, 20, 21, 39, 40, 41, 60, 61]] == [
        0,
        0,
        0,
        2,
        2,
        2,
        3,
        3,
        4,
    ]
    for previous in range(3):
        events = [{"source": 0}] + [{"source": None}] * previous
        tick = len(events)
        estimate = predict(events, tick)
        assert estimate["forced_stop_at"] == (4 if previous else None)
        assert estimate["available_refusals"] == 2 - previous
        assert predict(events + [{"source": 2}] * 4, tick) == estimate
        for elapsed in range(1, 81):
            release, clock = CommandClock(20).advance(0, elapsed)
            loss = int(release == "discard")
            while not clock.available:
                state, clock = clock.advance(clock.tick, None)
                assert state == "busy"
                loss += 1
            assert slots_lost(20, elapsed) == loss


@pytest.fixture
def late():
    import gzip

    from examples.qualification.command_delivery.packet import SCHEMA
    from examples.qualification.command_delivery.review import PACKET
    from nisayon.engine.io import decode_json
    from nisayon.qualification.bundle import _read_bundle

    _, files, _ = _read_bundle(PACKET / "challenge.nisayon.zip", schema=SCHEMA)

    def get(i):
        req = decode_json(files[f"evidence/{i:02}.start.json"])
        trial = decode_json(gzip.decompress(files[f"evidence/{i:02}.result.json.gz"]))
        return req, trial

    return get


@pytest.mark.parametrize(
    "fault",
    [
        "age",
        "residual",
        "output",
        "release",
        "continuation",
        "cost",
        "skip",
        "clock",
        "terminate",
        "preimage",
        "support",
    ],
)
def test_independent_review_rejects_adverse_edits(late, fault):
    from examples.qualification.command_delivery.audit import audit

    req, trial = late(2 if fault == "skip" else 1)
    events = trial["events"]
    job = events[-1]
    if fault == "age":
        job["source"] = job["tick"]
    if fault == "residual":
        job["retry"]["first_violation"] = 0
    if fault == "output":
        events[10]["torque"][0] += 0.0001
    if fault == "release":
        job["release"] = True
    if fault == "continuation":
        job["torque"][0] += 0.1
    if fault == "cost":
        trial["trace"]["cost"]["host_misses"] += 1
    if fault == "skip":
        events[121]["duration_ns"] = 1
    if fault == "clock":
        job["duration_ns"] -= 1
    if fault == "terminate":
        trial["trace"]["cost"]["terminal_repeats"] = 2
    if fault == "preimage":
        job["retry"]["second"][0] += 1e3
    if fault == "support":
        trial["trace"]["rows"][22][5] = False
    with pytest.raises(ValueError):
        audit(req, trial)


def test_late_retry_has_no_authority(late):
    import copy

    from examples.qualification.command_delivery.audit import audit, check_prefix

    req, trial = late(1)
    report = audit(req, trial)
    assert report["task"]["outcome"] == "unresolved"
    assert report["discarded"] == [332] and not report["retries"][0]["issued"]
    assert trial["events"][-1]["proposed"] and not trial["events"][-1]["release"]
    other = copy.deepcopy(trial)
    other["events"][20]["sensor"] = "d" * 64
    with pytest.raises(ValueError, match="sensor prefix"):
        check_prefix(trial, other, 332)
    req, trial = late(2)
    report = audit(req, trial)
    assert report["skips"] == [121] and report["discarded"] == [120]
    assert report["task"]["outcome"] == "supported"


def test_exposed_inputs_and_unqualified_claims_cannot_reserve(tmp_path):
    from examples.qualification.command_delivery.plan import grid
    from examples.qualification.command_delivery.review import reserve

    with pytest.raises(ValueError):
        reserve({"winner": None}, tmp_path / "fixture")
    with pytest.raises(ValueError):
        grid(
            "confirm",
            winner="immediate",
            panel=[{"seed": 3, "mass_g": m} for m in [160, 190, 210, 240]],
        )
    assert not list(tmp_path.iterdir())


def test_pending_budget_is_the_original_edge():
    from nisayon.engine.pending_delivery import PendingClock, review_pending

    boundary = 20_000_000
    clock = PendingClock(boundary)
    _, clock = clock.advance(0, 40_479_583)
    assert not clock.available
    with pytest.raises(ValueError):
        clock.advance(1, 1)
    state, clock = clock.advance(1, None)
    assert state == "busy" and clock.budget_ns == 19_520_417
    state, ready = clock.advance(2, clock.budget_ns)
    assert state == "ready" and ready.budget_ns == boundary
    state, late = clock.advance(2, clock.budget_ns + 1)
    assert state == "discard" and late.budget_ns == boundary - 1
    with pytest.raises(ValueError):
        review_pending(boundary, [(0, 40_479_583, None), (1, None, None), (2, 19_520_418, 2)])
    with pytest.raises(ValueError):
        review_pending(boundary, [(0, 21_000_000, None), (1, 1, 0)])


def test_pending_multiple_occupied_slots_against_absolute_completion_times():
    from nisayon.engine.pending_delivery import PendingClock, review_pending

    for values in product([0, 1, 2, 3, 4, 5], repeat=4):
        clock = PendingClock(2)
        events = []
        expected = []
        for d in values:
            while not clock.available:
                events.append((clock.tick, None, None))
                expected.append(("busy", 0))
                _, clock = clock.advance(clock.tick, None)
            budget = clock.budget_ns
            tick = clock.tick
            result, clock = clock.advance(tick, d)
            events.append((tick, d, tick if result == "ready" else None))
            expected.append((result, budget))
        assert review_pending(2, events) == expected


def test_pending_age_and_earlier_delays_are_obligations():
    from examples.qualification.command_delivery.audit import handover_clock

    period = 20_000_000
    # A prior overrun is replayed with skip. Only the second opens a pending slot.
    prefix = [period + 1, None, period + 3]
    request = dict(late=2, prefix_ns=prefix, schedule="edge")
    durations = prefix + [period - 3]
    budgets = [period, 0, period, period - 3]
    events = [
        dict(
            tick=i,
            duration_ns=x,
            budget_ns=y,
            age_at_edge_ns=24_000_000 if i else None,
            source=3 if i == 3 else None,
        )
        for i, (x, y) in enumerate(zip(durations, budgets, strict=True))
    ]
    assert handover_clock(request, events) == ["discard", "busy", "discard", "ready"]
    for index, key, value in [
        (0, "duration_ns", 1),
        (3, "budget_ns", period),
        (3, "age_at_edge_ns", 40_000_001),
        (3, "duration_ns", period - 2),
    ]:
        broken = [dict(e) for e in events]
        broken[index][key] = value
        with pytest.raises(ValueError):
            handover_clock(request, broken)

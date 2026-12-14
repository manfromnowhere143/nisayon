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


def test_full_retained_decision_and_failed_prediction():
    from examples.qualification.command_delivery.review import recompute

    result = recompute()
    assert result["returned"] == 158
    assert result["winner"] is None and result["confirmation"] == "not_opened"
    fixed, measured = (result["arms"][k] for k in ("fixed", "measured"))
    assert [fixed[k]["interventions"] for k in ("immediate", "last")] == [22, 2]
    assert measured["immediate"]["outcomes"] == {"supported": 7, "unresolved": 1}
    misses = [m for pair in result["clocks"] for m in pair["misses"]]
    assert len(misses) == 7 and not any(m["retry"] for m in misses)
    modes = result["pending"]["costs"]
    assert [
        modes[k]["outcomes"]["supported"]
        for k in ("skip", "edge", "beyond", "timed_skip", "timed_pending")
    ] == [3, 7, 4, 3, 6]
    assert sum(r["predicted_expiry"] for r in result["window"].values()) == 8
    arms = [x for x in result["carry"]["matrix"] if x["tick"] == 175]
    assert [x["end"] for x in arms] == ["fall", "fall", "horizon", "horizon"]
    updates = [x for x in result["observation"]["cases"] if x["update"]]
    assert [x["tick"] for x in updates if not x["matches_prediction"]] == [378]
    cases = result["landing"]["cases"]
    assert all(x["matches_prediction"] for x in cases)
    assert [x["tick"] for x in cases if not x["fits"]] == [175, 175]
    assert [x["first_confirmed_in_window"] for x in cases if x["tick"] == 378] == [380, 379]


def test_bad_study_pin_and_exposed_seed_even_if_mass_changes():
    from examples.qualification.command_delivery.plan import CASES
    from examples.qualification.command_delivery.review import distinct_seeds, recompute

    with pytest.raises(ValueError, match="unexpected study pin"):
        recompute(expected="0" * 64)
    with pytest.raises(ValueError, match="previously used reset seed"):
        distinct_seeds([{"mass_g": 160, "seed": CASES[0]["condition"]["seed"]}])


def test_observation_is_separate_from_observed_support():
    from examples.qualification.command_delivery.state_review import _advance, _snapshot

    previous = {"delay": 1.58, "count": 2, "confirmed": False}
    current = {
        "count": 3,
        "confirmed": True,
        "anchor": [0.1, 0.1, 0.0],
        "phase": 379 * 0.02 - 1.58,
        "reliable": True,
        "force": 20.001,
        "tick": 3788,
        "delay": 1.58,
    }
    _advance(previous, _snapshot(current, 379), 379, False)
    for change in (
        dict(reliable=False),
        dict(force=20.0),
        dict(tick=3778),
        dict(anchor=None),
        dict(phase=0.0),
        dict(delay=1.59),
    ):
        with pytest.raises(ValueError):
            _advance(previous, _snapshot(current | change, 379), 379, False)
    with pytest.raises(ValueError):
        _advance(previous, current, 379, True)


def test_edited_shadow_and_warm_start():
    import gzip

    from examples.qualification.command_delivery import audit, carry, review
    from examples.qualification.command_delivery.packet import SCHEMA
    from examples.qualification.command_delivery.state_review import verify_switch
    from nisayon.engine.io import decode_json
    from nisayon.qualification.bundle import _read_bundle

    _, files, _ = _read_bundle(review.PACKET / "carry.nisayon.zip", schema=SCHEMA)
    req = decode_json(files["evidence/09.start.json"])
    trial = decode_json(gzip.decompress(files["evidence/09.result.json.gz"]))
    proof = trial.pop("switch")
    pair = carry.reference(review.PACKET)[req["origin"], req["late"]]
    record = audit.audit(req, trial)
    assert verify_switch(trial, proof, pair, record)["matches"] == ["skip"]
    for edit in (
        {"selected": proof["before"]},
        {"commands": "0" * 64},
        {"sensors": "a" * 64},
        {"selected_tick": 1758},
        {"shadow_ns": record["cost"]["total_ns"]},
    ):
        with pytest.raises(ValueError):
            verify_switch(trial, proof | edit, pair, record)

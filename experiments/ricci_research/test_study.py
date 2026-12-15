"""Independent finite controls for the published studies."""

from itertools import combinations, product

import numpy as np
import pytest

from nisayon.engine.io import canonical_bytes, decode_json

from . import finger, pair, review
from .assess import finger_results, gauge, palm_results
from .delay import radius, transition
from .recovery import WINDOW, forced_stop


@pytest.fixture(scope="module")
def data():
    return review.load()


def test_replay_all_summary_checks():
    result = review.review()
    assert result["matched_branches"] == 16
    assert result["deployment"] == "unresolved"
    assert result["recovery"]["tried"] == 22
    assert result["g1"]["compound"]["end"] == "fall"
    assert result["finger"]["resolution_flips"] == 0
    assert result["finger"]["same_servo_mm"] == [60]
    assert result["finger"]["without_reposition_mm"] == []
    assert result["palms"]["original-free"]["contact"]["both"] == 0
    assert result["palms"]["split-free"]["contact"]["both"] == 8
    assert result["palms"]["split-jaw"]["solo"]["different_traces"] == 8
    assert result["palms"]["split-3000"]["wait"]["both"] == 16


def test_guard_bound_by_simulating_refusals(data):
    rows = decode_json(data["recovery.json"])["assignments"]
    for n in range(7):
        for times in combinations(WINDOW, n):
            consecutive = 0
            stopped = False
            for release in WINDOW:
                consecutive = 0 if release in times else consecutive + 1
                if consecutive == 3:
                    stopped = True
                    break
            assert forced_stop(times) is stopped
            if n <= 2:
                row = next(r for r in rows if r["timely"] == list(times))
                assert row["outcome"]["completed"] is not stopped
                if stopped:
                    assert row["releases"] == release + 1
                    assert row["outcome"]["censored"]


def test_gauge_bound_by_direct_readings(data):
    result = finger_results(decode_json(data["finger.json.gz"])["rows"])
    for job in result["jobs"].values():
        menu = {int(k): {tuple(action) for action in v} for k, v in job["admitted"].items()}
        # Half-millimetre grid includes all possible midpoints for integer lengths.
        ambiguous = []
        for r in range(21):
            for reading in range(100, 181):
                options = [v for k, v in menu.items() if abs(reading - 2 * k) <= r]
                if options and not set.intersection(*options):
                    ambiguous.append(r / 2)
        assert min(ambiguous) == job["gauge"]["critical_radius_mm"]
    assert gauge({1: {0, 1}, 2: {1, 2}, 3: {2, 0}})["compatible_mm"] == [1, 2, 3]
    assert gauge({1: {0}, 2: {0}})["status"] == "shared_without_measurement"


def test_delay_free_axis_against_integrated_velocity():
    for mass, name in product((0.022, 0.025, 0.03, 0.08), ("original", "soft", "split")):
        a = transition(name, mass)
        x, v, u, z = 0.002, 0.1, -1.0, 0.003
        decay = np.exp(-2 * 0.002 / mass)
        expected_v = u / 2 + (v - u / 2) * decay
        expected_x = x + u * 0.001 + (v - u / 2) * mass / 2 * (1 - decay)
        np.testing.assert_allclose((a @ [x, v, u, z])[:2], [expected_x, expected_v], atol=1e-15)
    assert radius("original") > 1
    assert radius("soft") < 1 and radius("split") < 1


def test_rollout_or_stale_claim(data):
    rows = decode_json(data["finger.json.gz"])["rows"]
    for i in (0, 17, 19, 1703):
        case = finger.Trial(**rows[i]["case"])
        assert finger.acquire(case) == rows[i]
    with pytest.raises(ValueError):
        finger_results(rows[:-1])
    rows[17]["completed"] = False
    with pytest.raises(ValueError):
        finger_results(rows)


@pytest.mark.parametrize("name", ["soft-3000", "split-free", "split-jaw", "original-free"])
def test_reproduce_both_operations(name, data):
    packet = decode_json(data[name + ".json.gz"])
    expected = packet["records"][-4]
    case = pair.PairTrial(**expected["case"])
    rows, starts = pair.simulate(case, packet["controller"], support=packet["support"])
    assert expected == pair.score(case, rows, starts, support=packet["support"])
    with pytest.raises(ValueError):
        pair.score(case, rows[:-1], starts)
    expected["operations"].pop()
    with pytest.raises(ValueError):
        palm_results(packet)


@pytest.mark.parametrize("key", ["queue", "admission", "count", "labels"])
def test_reviewer_rejects_mismatches(data, key):
    packets = data.copy()
    if key == "queue":
        name = "deadline-227.checkpoint.json"
        damaged = decode_json(packets[name])
        damaged["queue"] = None
    elif key == "admission":
        name = "nominal-300.trace.json.gz"
        damaged = decode_json(packets[name])
        damaged["timeline"][300]["admission"] = None
    elif key == "count":
        name = "branches.json"
        damaged = decode_json(packets[name])
        damaged["runs"][0]["paths"].pop()
    else:
        name = "recovery.json"
        damaged = decode_json(packets[name])
        damaged["assignments"].pop(1)
    packets[name] = canonical_bytes(damaged)
    with pytest.raises(ValueError):
        (review._recovery if key == "labels" else review._branches)(packets)


def test_contact_start_needs_signal():
    assert not pair.press_start("contact", 550, False)
    assert pair.press_start("contact", 550, True)
    assert not pair.press_start("wait", 538, True)
    assert pair.press_start("wait", 540, False)
    assert pair._longest([False, True, True, True, False, True]) == 2

from dataclasses import replace

import pytest

from .diagnose import MS, UNKNOWN, Durations, diagnose
from .review import check_sync, verify_probes
from .study import LABELS, decision


def call(**kw):
    sample = Durations(MS, MS, MS, 4 * MS, 4 * MS, MS)
    return replace(sample, **{k: v * MS for k, v in kw.items()})


@pytest.mark.parametrize(
    "sample,answer",
    [
        (call(), "sham"),
        (Durations(20 * MS + 1), "driver"),
        (call(dispatch=24), "dispatch"),
        (call(elapsed=28), "wait"),
        (call(elapsed=28, cpu=28), "cpu"),
        (call(delivery=24), "delivery"),
        (call(elapsed=16, delivery=12), UNKNOWN),
        (Durations(20 * MS), UNKNOWN),
        (Durations(2 * MS, 18 * MS), UNKNOWN),
        (call(cpu=24), UNKNOWN),
        (call(queue=16, delivery=24), UNKNOWN),
        (replace(call(delivery=24), cpu=None), UNKNOWN),
        (replace(call(), cpu=True), UNKNOWN),
    ],
)
def test_relative_clocks(sample, answer):
    assert diagnose(sample) == answer


def test_identical_elapsed_clocks_cannot_separate_worker_modes():
    for cpu in (4, 28):
        sample = call(elapsed=28, cpu=cpu)
        assert diagnose(sample, elapsed_only=True) == UNKNOWN
        assert diagnose(replace(sample, cpu=None)) == UNKNOWN


def test_missing_and_misplaced_pause():
    packet = {
        "record": {"events": [{"job": None, "latched": 10, "prepared": 26 * MS}]},
        "probes": [],
    }
    spec = {"schedule": [[0, "driver"]]}
    with pytest.raises(ValueError, match="missing injection"):
        verify_probes(packet, spec)
    packet["probes"] = [[0, "driver", 0, 24 * MS, 10]]
    with pytest.raises(ValueError, match="reversed"):
        verify_probes(packet, spec)
    packet["probes"][0][2] = 100
    with pytest.raises(ValueError, match="short disturbance"):
        verify_probes(packet, spec)


def test_clock_interval_and_missing_probe():
    packet = {
        "processes": [1, 2],
        "sync": [[i, i + 1, i + 4] for i in range(0, 50, 10)],
        "record": {"origin": 60},
    }
    assert check_sync(packet) == [-3, 1]
    packet["sync"].pop()
    with pytest.raises(ValueError, match="clock samples"):
        check_sync(packet)


def test_mixed_or_erased_data_cannot_pass_on_counts_alone():
    rows = [
        dict(
            label=k,
            diagnosis=k if k != "mixed" else UNKNOWN,
            elapsed=UNKNOWN,
            exposed=True,
            window=i % 2,
            trace=bool(i % 4 < 2),
            erased=UNKNOWN,
        )
        for i in range(8)
        for k in LABELS
    ]
    assert decision(rows)["pass"]
    rows[-1]["diagnosis"] = "delivery"
    assert not decision(rows)["pass"]
    with pytest.raises(ValueError, match="incomplete"):
        decision(rows[:-1])

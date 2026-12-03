import itertools
from pathlib import Path

import pytest

from experiments.ricci_phase03.materialize import candidate_policy
from experiments.ricci_phase03.phase_clock import LandingClock


def test_all_short_support_histories_against_independent_automaton():
    # A run-length state machine, independent of the producer's delay arithmetic.
    for support in itertools.product((False, True), repeat=9):
        clock = LandingClock()
        phase, streak, confirmed = 297, 0, False
        for tick, measured in enumerate(support, start=298):
            phase += 1
            latch = False
            if phase >= 299 and not confirmed:
                phase = 299
                streak = streak + 1 if measured else 0
                if streak == 3:
                    confirmed = latch = True
            row = clock.update(tick, measured)
            assert row.phase_tick == phase
            assert row.target_tick == (phase + 1 if confirmed else min(phase + 1, 299))
            assert row.wait_ticks == tick - phase
            assert (row.confirmations, row.confirmed, row.latch_contact) == (
                streak,
                confirmed,
                latch,
            )


def test_no_future_landing_and_missing_update_breaks_streak():
    clock = LandingClock()
    assert clock.update(298, True).target_tick == 299
    assert clock.update(299, True).target_tick == 299
    assert clock.update(300, True).target_tick == 299
    assert clock.update(302, True).confirmations == 1
    assert clock.update(303, True).target_tick == 299
    assert clock.update(304, True).latch_contact
    assert clock.update(305, False).target_tick == 301
    assert not clock.update(306, False).latch_contact


def test_long_wait_has_exact_phase_and_no_extrapolation():
    clock = LandingClock()
    for tick in range(1, 10_000):
        row = clock.update(tick, False)
        assert row.phase_tick == min(tick, 299)
        assert row.target_s <= 5.98


@pytest.mark.parametrize(
    "tick,support,horizon",
    [
        (True, True, 1),
        (-1, True, 1),
        (1.0, True, 1),
        (1_000_001, True, 1),
        (1, 1, 1),
        (1, True, True),
        (1, True, 2),
        (1, True, -1),
    ],
)
def test_invalid_inputs_refused(tick, support, horizon):
    with pytest.raises(ValueError):
        LandingClock().update(tick, support, horizon)


def test_repeated_or_backward_tick_refused():
    clock = LandingClock()
    clock.update(300, False)
    for tick in (300, 299):
        with pytest.raises(ValueError):
            clock.update(tick, True)


def test_source_drift_refused():
    original = (
        Path(__file__).resolve().parents[2] / "ricci_brain01/ricci_brain/policy.py"
    ).read_text()
    candidate = candidate_policy(original)
    compile(candidate, "candidate_policy.py", "exec")
    assert "self.phase_clock.update" in candidate
    with pytest.raises(ValueError):
        candidate_policy(original + "\n")

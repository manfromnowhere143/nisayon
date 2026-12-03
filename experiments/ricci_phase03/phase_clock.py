"""Sampled landing semantics for the pinned 50 Hz research controller.

This is a candidate task-clock change, not a controller qualification. Sensor,
solver, command admission and physical evaluation remain separate authorities.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class PhaseSample:
    phase_tick: int
    target_tick: int
    wait_ticks: int
    confirmations: int
    confirmed: bool
    latch_contact: bool

    @property
    def phase_s(self):
        return self.phase_tick / 50

    @property
    def target_s(self):
        return self.target_tick / 50

    @property
    def wait_s(self):
        return self.wait_ticks / 50


class LandingClock:
    """Hold at tick 299 until three consecutive supported control updates.

    Prediction cannot cross the landing guard before observed confirmation.
    Gaps break the confirmation streak; no contact evidence is interpolated.
    A confirmed landing is latched, as in Brain 01. Later loss of support is
    handled by its existing estimator, controller and command supervisor.
    """

    def __init__(self):
        self.last_tick = -1
        self.wait_ticks = 0
        self.confirmations = 0
        self.confirmed = False

    def update(self, tick: int, supported: bool, prediction_ticks: int = 1) -> PhaseSample:
        if type(tick) is not int or not self.last_tick < tick <= 1_000_000:
            raise ValueError("strictly increasing bounded control tick required")
        if type(supported) is not bool or type(prediction_ticks) is not int:
            raise ValueError("explicit support and integer prediction required")
        if prediction_ticks not in (0, 1):
            raise ValueError("only current or next control boundary supported")
        if tick != self.last_tick + 1:
            self.confirmations = 0
        phase = tick - self.wait_ticks
        latch = False
        if phase >= 299 and not self.confirmed:
            self.wait_ticks = tick - 299
            phase = 299
            self.confirmations = self.confirmations + 1 if supported else 0
            if self.confirmations >= 3:
                self.confirmed = latch = True
        target = phase + prediction_ticks
        if not self.confirmed:
            target = min(target, 299)
        self.last_tick = tick
        return PhaseSample(
            phase, target, self.wait_ticks, self.confirmations, self.confirmed, latch
        )

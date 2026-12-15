"""Single-shot requests from delivered observations and the worker's own command history."""

from collections import deque
from dataclasses import dataclass
from math import asin, hypot

from nisayon.engine.contact_rules import require

RULES = ("original", "immediate", "bank", "support", "level", "simple", "rise")


@dataclass(frozen=True)
class Sample:
    acquired: float
    delivered: float
    valid: tuple
    gyro: tuple
    left_n: float
    quat: tuple
    phase: float
    reliable: bool
    alarm: bool


class Warning:
    def __init__(self, rule):
        require(rule in RULES, "unknown signal")
        self.rule = rule
        self.miss = None
        self.previous = None
        self.fired = None
        self.transfer = None
        self.rates = deque(maxlen=3)

    def dispatch(self, tick, repeats):
        # In the serial receiver an accepted worker reply and a nonzero
        # fallback streak at the very next job identify a missed delivery.
        # A missing job, a startup veto or an ambiguous gap cannot do this.
        if self.miss is None and self.previous == (tick - 1, True) and repeats > 0:
            self.miss = tick - 1
        self.previous = None

    def finish(self, tick, accepted):
        self.previous = (tick, accepted)

    def observe(self, tick, s):
        if not (
            all(s.valid[:3])
            and 0 <= s.acquired <= s.delivered <= 0.02 * tick + 1e-10
            and 0.02 * tick - s.acquired <= 0.040 + 1e-9
        ):
            self.rates.clear()
            return False
        if self.rates and (
            self.rates[-1][0] != tick - 1 or abs(s.acquired - self.rates[-1][1] - 0.02) > 1e-9
        ):
            self.rates.clear()
        self.rates.append((tick, s.acquired, s.gyro[0]))
        if self.transfer is None and s.phase >= 6 - 1e-9:
            self.transfer = tick
        if self.miss is None or self.fired is not None:
            return False
        hit = False
        if self.rule == "immediate":
            hit = True
        elif self.rule == "bank":
            hit = s.alarm
        elif self.rule == "support":
            hit = self.transfer is not None and not s.reliable
        elif self.transfer == tick or (
            self.rule == "level" and self.transfer is not None and s.phase <= 7.5
        ):
            if self.rule in ("simple", "level"):
                tilt = 2 * asin(min(1.0, hypot(*s.quat[1:3])))
                hit = tilt >= 0.13 or hypot(*s.gyro[:2]) >= 0.03 or s.left_n < 5
            elif self.rule == "rise":
                hit = (
                    len(self.rates) == 3
                    and s.reliable
                    and s.left_n > 20
                    and abs(s.gyro[0] - self.rates[0][2]) >= 0.020
                )
        if hit:
            self.fired = tick
        return bool(hit)

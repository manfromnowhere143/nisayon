"""Periodic command delivery with one nonpreemptive worker and no backlog.

The caller supplies durations in a single monotone time base. Tick k samples
at k*period. Its result can first affect interval k+1. A command that misses
that edge may never be used, even after the worker becomes free. A separate
supervisor must supply the missing output. This module makes no assumption
that holding a torque or skipping an update is physically admissible.
"""

from dataclasses import dataclass


def _integer(value, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError("invalid integer duration or tick")
    return value


@dataclass(frozen=True, slots=True)
class CommandClock:
    """Advance one release at a time, including occupied slots."""

    period_ns: int
    tick: int = 0
    occupied: int = 0

    def __post_init__(self):
        _integer(self.period_ns, 1)
        _integer(self.tick)
        _integer(self.occupied)

    @property
    def available(self):
        return self.occupied == 0

    def advance(self, tick: int, duration_ns: int | None):
        if _integer(tick) != self.tick:
            raise ValueError("missing or out-of-order release")
        if self.available:
            elapsed = _integer(duration_ns)
            # Exactly on the edge leaves the next release available.
            remaining = max(0, (elapsed - 1) // self.period_ns)
            disposition = "discard" if remaining else "ready"
        else:
            if duration_ns is not None:
                raise ValueError("overlapping worker jobs")
            remaining = self.occupied - 1
            disposition = "busy"
        return disposition, CommandClock(self.period_ns, tick + 1, remaining)


def review_deliveries(period_ns, events):
    """Reconstruct decisions independently using absolute completion times.

    Each tuple is (release tick, duration or None for a missed release,
    commanded source tick or None for a local fallback). A timely job can
    still be vetoed by the controller. Audit its veto under the caller's rule.
    """
    period = _integer(period_ns, 1)
    free = 0
    states = []
    for i, (tick, duration, source) in enumerate(events):
        if _integer(tick) != i:
            raise ValueError("broken release order")
        start = i * period
        if free > start:
            if duration is not None:
                raise ValueError("worker still occupied")
            state = "busy"
        else:
            free = start + _integer(duration)
            state = "ready" if free <= start + period else "discard"
        if source is not None and (_integer(source) != i or state != "ready"):
            raise ValueError("late, skipped or stale command entered queue")
        states.append(state)
    return states

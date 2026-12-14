"""One nonpreemptive worker with at most one unexpired input.

Each release owns its original output edge. Work may start partway into
the release interval. Queueing a sensor input never extends its deadline.
The policy and its original supervisor must still approve a timely output.
"""

from dataclasses import dataclass

from .command_delivery import _integer


@dataclass(frozen=True, slots=True)
class PendingClock:
    """Carry outstanding work in nanoseconds across release boundaries."""

    period_ns: int
    tick: int = 0
    debt_ns: int = 0

    def __post_init__(self):
        _integer(self.period_ns, 1)
        _integer(self.tick)
        _integer(self.debt_ns)

    @property
    def budget_ns(self):
        """Time left for this input. A fully occupied slot cannot start work."""
        return max(0, self.period_ns - self.debt_ns)

    @property
    def available(self):
        return self.budget_ns > 0

    def advance(self, tick: int, service_ns: int | None):
        if _integer(tick) != self.tick:
            raise ValueError("missing or out-of-order release")
        if self.available:
            cost = _integer(service_ns)
            state = "ready" if cost <= self.budget_ns else "discard"
        else:
            if service_ns is not None:
                raise ValueError("no time left to start this release")
            state, cost = "busy", 0
        remaining = max(0, self.debt_ns + cost - self.period_ns)
        return state, PendingClock(self.period_ns, tick + 1, remaining)


def review_pending(period_ns, events):
    """Return dispositions and start budgets using absolute timestamps.

    Input tuples contain (release tick, service duration or None, source
    tick or None). An independent supervisor supplies fallback when source
    is None. Each transmitted non-fallback command must be fresh and timely.
    """
    period = _integer(period_ns, 1)
    free = 0
    records = []
    for i, (tick, duration, source) in enumerate(events):
        if i != _integer(tick):
            raise ValueError("broken release order")
        start = max(i * period, free)
        deadline = (i + 1) * period
        if start >= deadline:
            if duration is not None:
                raise ValueError("started expired job")
            state = "busy"
        else:
            free = start + _integer(duration)
            state = "ready" if free <= deadline else "discard"
        if source is not None and (_integer(source) != i or state != "ready"):
            raise ValueError("invalid command for release")
        records.append((state, max(0, deadline - start)))
    return records

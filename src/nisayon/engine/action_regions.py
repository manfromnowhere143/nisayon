"""Exact send/hold regions on one deterministic seven-channel control path.

These are constraints on an observed path. Inferring the same closed-loop
future additionally requires identical reset and exogenous inputs, and no
other influence of the threshold. The reader never executes a policy.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .io import canonical_bytes


def _threshold(value):
    if type(value) is not float or not 0.0 <= value <= 2.0:
        raise ValueError("threshold must be a finite float in [0, 2]")
    return value


def _vector(values):
    if (
        not isinstance(values, (list, tuple))
        or len(values) != 7
        or any(type(x) is not float or not -1.0 <= x <= 1.0 for x in values)
    ):
        raise ValueError("expected seven finite normalized floats")
    return tuple(values)


@dataclass(frozen=True)
class Region:
    """Closed endpoints on the binary64 lattice, including strict send edges."""

    first: float
    last: float

    def __post_init__(self):
        if _threshold(self.first) > _threshold(self.last):
            raise ValueError("inconsistent send and hold constraints")

    @property
    def next_threshold(self) -> float | None:
        return None if self.last == 2.0 else math.nextafter(self.last, math.inf)

    def contains(self, threshold: float) -> bool:
        return self.first <= _threshold(threshold) <= self.last


class ThresholdSender:
    """Send at reset and after any hold. Otherwise send iff L-infinity change > d."""

    def __init__(self, threshold: float):
        self._threshold = _threshold(threshold)
        self._held = None
        self._refresh = True
        self._first = 0.0
        self._last = 2.0

    def step(self, proposal: list[float]) -> tuple[bool, list[float]]:
        vector = _vector(proposal)
        send = self._refresh
        if not self._refresh:
            delta = max(abs(x - y) for x, y in zip(vector, self._held, strict=True))
            send = delta > self._threshold
            if send:
                self._last = min(self._last, math.nextafter(delta, -math.inf))
            else:
                self._first = max(self._first, delta)
        if send:
            self._held = vector
        self._refresh = not send
        return send, list(self._held)

    @property
    def region(self) -> Region:
        """Region for the observed prefix only. Completion must be checked separately."""
        return Region(self._first, self._last)


def check_path(proposals, issued, sends, *, threshold: float) -> Region:
    """Reconstruct a region without invoking the sender or accepting producer bounds.

    Recompute every update, including its exact signed-zero representation.
    This validates interface arithmetic only. It cannot certify execution,
    reset identity, completeness, or the dynamics of an unseen successor.
    """
    previous = None
    refresh = True
    lower = 0.0
    strict_upper = None
    for proposed, actual, sent in zip(proposals, issued, sends, strict=True):
        proposed, actual = _vector(proposed), _vector(actual)
        if type(sent) is not bool or (refresh and not sent):
            raise ValueError("missing mandatory send or invalid send bit")
        if not refresh:
            # A hold requires all seven distances <= d. A voluntary send
            # requires at least one distance > d. Keep the strict edge here.
            largest = max(abs(proposed[i] - previous[i]) for i in range(7))
            if sent:
                if largest == 0.0:
                    raise ValueError("a zero change cannot trigger a send")
                strict_upper = largest if strict_upper is None else min(strict_upper, largest)
            else:
                lower = max(lower, largest)
        expected = proposed if sent else previous
        if canonical_bytes(expected) != canonical_bytes(actual):
            raise ValueError("issued vector does not match the recorded send decision")
        previous = actual
        refresh = not sent
    if previous is None:
        raise ValueError("empty control path")
    last = 2.0 if strict_upper is None else math.nextafter(strict_upper, 0.0)
    result = Region(lower, last)
    if not result.contains(threshold):
        raise ValueError("path excludes the actual threshold")
    return result

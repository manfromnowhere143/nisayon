"""Finite offline review of a binary drive interruption inside one interval.

Each sample describes one equal-duration step of the *actual* drive.
A loss is True, ordinary actuation is False and missing is None. The
model assumes a common binary interruption, a known step grid and exact
observations. A command receipt is not an observation of actuation.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import product

# Exhaustive over at most 1024 histories. No claim for continuous faults.
MAX_STEPS = 10
Losses = tuple[int, ...]


@dataclass(frozen=True, slots=True)
class ActuationReview:
    """Every compatible history, any gaps in the supplied task table, and its consensus."""

    possible: tuple[Losses, ...]
    missing: tuple[Losses, ...]
    outcome: str


def _pattern(steps: object, n: int) -> Losses:
    if not isinstance(steps, tuple) or any(type(k) is not int or not 0 <= k < n for k in steps):
        raise ValueError("expected a tuple of in-range step indices")
    if tuple(sorted(set(steps))) != steps:
        raise ValueError("loss indices must be strictly increasing")
    return steps


def loss_moments(steps: Losses) -> tuple[int, int, int]:
    """Count, sum and sum of squares of zero-based lost step indices."""
    values = _pattern(steps, MAX_STEPS)
    return len(values), sum(values), sum(k * k for k in values)


def review_actuation(
    samples: Sequence[bool | None],
    *,
    moments: tuple[int | None, int | None, int | None] = (None, None, None),
    outcomes: Mapping[Losses, str] | None = None,
    max_sample_errors: int = 0,
) -> ActuationReview:
    """Find compatible losses and a common outcome under one fixed history.

    A caller supplying task labels must establish the same reset, command,
    unaffected history, intervention and evaluation rule for every label.
    Each supplied moment must be exact. At most max_sample_errors of the
    nonmissing sample bits may be inverted. This does not cover shared
    timebase or moment errors. A missing bit spends no error allowance.
    Missing, unresolved or disagreeing outcomes keep the decision unresolved.
    Inconsistent measurements raise ValueError. No interpolated data, population
    inference, or authority to issue a command follows from this operation.
    """
    if not isinstance(samples, (tuple, list)) or not 1 <= len(samples) <= MAX_STEPS:
        raise ValueError("expected one to ten steps")
    if any(x is not None and type(x) is not bool for x in samples):
        raise ValueError("each loss sample must be True, False or None")
    if (
        not isinstance(moments, tuple)
        or len(moments) != 3
        or any(x is not None and (type(x) is not int or x < 0) for x in moments)
    ):
        raise ValueError("expected three nonnegative integer moments or missing entries")
    observed = sum(x is not None for x in samples)
    if type(max_sample_errors) is not int or not 0 <= max_sample_errors <= observed:
        raise ValueError("error allowance outside the measured samples")
    if outcomes is None:
        outcomes = {}
    if not isinstance(outcomes, Mapping):
        raise ValueError("expected task outcomes by loss pattern")
    for mask, label in outcomes.items():
        _pattern(mask, len(samples))
        if type(label) is not str or label not in ("supported", "rejected", "unresolved"):
            raise ValueError("unsupported task label")

    matches = []
    choices = [(False, True) if item is None or max_sample_errors else (item,) for item in samples]
    for row in product(*choices):
        if (
            max_sample_errors
            and sum(
                bit is not None and bit != value for bit, value in zip(samples, row, strict=True)
            )
            > max_sample_errors
        ):
            continue
        lost = tuple(k for k, disabled in enumerate(row) if disabled)
        if all(a is None or a == b for a, b in zip(moments, loss_moments(lost), strict=True)):
            matches.append(lost)
    if not matches:
        raise ValueError("loss samples contradict the moment record")
    missing = tuple(mask for mask in matches if mask not in outcomes)
    labels = {outcomes[mask] for mask in matches if mask in outcomes}
    result = labels.pop() if not missing and len(labels) == 1 else "unresolved"
    return ActuationReview(tuple(matches), missing, result)

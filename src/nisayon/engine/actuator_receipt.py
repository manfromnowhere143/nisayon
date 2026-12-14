"""Offline deadline evidence for serial command exchanges across two clocks.

A receipt timestamps *completed validation*. A reply reaching the sender
bounds that event from above. Neither observation proves physical actuation.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from nisayon.instrumentation.clocks import MAX_NS, integer

_RATE = 10**9


@dataclass(frozen=True, slots=True)
class Receipt:
    epoch: str
    tick: int
    command_sha256: str
    validated_ns: int  # receiver clock


@dataclass(frozen=True, slots=True)
class Exchange:
    epoch: str
    tick: int
    command_sha256: str
    release_ns: int
    sent_ns: int
    reply_ns: int | None
    receipt: Receipt | None


@dataclass(frozen=True, slots=True)
class Timing:
    """Bounds on validation latency in sender nanoseconds."""

    lower_ns: int | None
    upper_ns: int | None
    status: str


def _intersect(a, b):
    lo, hi = max(a[0], b[0]), min(a[1], b[1])
    if lo > hi:
        raise ValueError("inconsistent clock or transport evidence")
    return lo, hi


def _project(bounds, delta, drift):
    # ceil and floor are exact because the declared stamps are integer
    # observations. Reversing a path exchanges the two signed endpoints.
    radius = abs(delta) * drift // _RATE
    return bounds[0] + delta - radius, bounds[1] + delta + radius


def review_receipts(
    exchanges: Iterable[Exchange],
    deadline_ns: int,
    *,
    max_drift_ppb: int | None = None,
    shared_clock: bool = False,
) -> tuple[Timing, ...]:
    """Bound receipt times without assuming equal outbound and return delays.

    Supply one serial, ordered epoch with no clock resets. Default to the
    causal brackets alone. With a rate bound, every pair of adjacent observed
    receiver stamps separated by d must advance by d ± d*ppb/1e9 in sender
    time. Rate may vary between pairs. A zero bound still allows an unknown
    constant offset. Shared-clock mode instead requires the same epoch and
    origin. A missing reply or receipt is unresolved. Inconsistency is invalid.

    Forward then backward interval propagation gives exact marginal integer
    projections for this path of difference constraints. Suffix evidence is
    retrospective. Never use it to authorize an earlier output.
    """
    integer(deadline_ns, "deadline_ns")
    if type(shared_clock) is not bool or (shared_clock and max_drift_ppb is not None):
        raise ValueError("choose one clock relation")
    if max_drift_ppb is not None:
        integer(max_drift_ppb, "max_drift_ppb", 0, _RATE - 1)
    jobs = tuple(exchanges)
    if not jobs:
        raise ValueError("an empty exchange log is not timing evidence")
    estimates = [Timing(None, None, "unresolved")] * len(jobs)
    stamps, intervals, indices = [], [], []
    tick = last_receiver = -1
    earliest = 0
    for i, job in enumerate(jobs):
        if (
            not isinstance(job, Exchange)
            or not isinstance(job.epoch, str)
            or not job.epoch.strip()
            or job.epoch != jobs[0].epoch
        ):
            raise ValueError("mixed or missing epoch")
        tick = integer(job.tick, "tick", tick + 1)
        start = integer(job.release_ns, "release_ns", earliest)
        sent = integer(job.sent_ns, "sent_ns", start)
        earliest = sent if job.reply_ns is None else integer(job.reply_ns, "reply_ns", sent)
        key = job.command_sha256
        if (
            not isinstance(key, str)
            or len(key) != 64
            or any(c not in "0123456789abcdef" for c in key)
        ):
            raise ValueError("invalid command digest")
        item = job.receipt
        if item is None:
            continue
        if not isinstance(item, Receipt) or (
            item.epoch,
            integer(item.tick, "receipt tick"),
            item.command_sha256,
        ) != (job.epoch, tick, key):
            raise ValueError("receipt for a different command")
        stamp = integer(item.validated_ns, "validated_ns", max(0, last_receiver))
        last_receiver = stamp
        span = (sent, job.reply_ns if job.reply_ns is not None else MAX_NS)
        if shared_clock:
            span = _intersect(span, (stamp, stamp))
        if stamps and max_drift_ppb is not None:
            span = _intersect(span, _project(intervals[-1], stamp - stamps[-1], max_drift_ppb))
        stamps.append(stamp)
        intervals.append(span)
        indices.append(i)
    if max_drift_ppb is not None:
        for i in range(len(stamps) - 2, -1, -1):
            prior = _project(intervals[i + 1], stamps[i] - stamps[i + 1], max_drift_ppb)
            intervals[i] = _intersect(intervals[i], prior)
    for i, (lo, hi) in zip(indices, intervals, strict=True):
        if jobs[i].reply_ns is None:
            continue
        lo -= jobs[i].release_ns
        hi -= jobs[i].release_ns
        status = "within" if hi <= deadline_ns else "overdue" if lo > deadline_ns else "unresolved"
        estimates[i] = Timing(lo, hi, status)
    return tuple(estimates)

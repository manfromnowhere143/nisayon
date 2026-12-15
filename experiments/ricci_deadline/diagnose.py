"""Classify only the durations observable in one exchange."""

from dataclasses import dataclass

from ..ricci_timing.contract import PERIOD

MS = 1_000_000
UNKNOWN = "unresolved"


@dataclass(frozen=True)
class Durations:
    prepare: int
    # None for all subsequent fields when the driver could not submit.
    queue: int | None = None
    dispatch: int | None = None
    elapsed: int | None = None
    cpu: int | None = None
    delivery: int | None = None


def observe(event, taken, release):
    prepared = event["prepared"] - release
    slot = event["job"]
    if slot is None:
        return Durations(prepared, None if taken is None else taken - event["prepared"])
    reply = slot["reply"]
    return Durations(
        prepared,
        taken - event["prepared"],
        reply["entry"] - taken,
        reply["returned"] - reply["entry"],
        reply["cpu"],
        slot["validated"] - reply["returned"],
    )


def diagnose(sample, *, elapsed_only=False):
    if type(sample.prepare) is not int or sample.prepare < 0:
        return UNKNOWN
    if sample.queue is None:
        if sample == Durations(sample.prepare) and sample.prepare > PERIOD:
            return "driver"
        return UNKNOWN
    times = (sample.prepare, sample.queue, sample.dispatch, sample.elapsed, sample.delivery)
    if any(type(t) is not int or t < 0 for t in times):
        return UNKNOWN
    if sample.queue >= 10 * MS or sample.prepare + sample.queue >= PERIOD:
        return UNKNOWN
    hits = [
        name
        for name, duration in (
            ("driver", sample.prepare),
            ("dispatch", sample.dispatch),
            ("delivery", sample.delivery),
        )
        if duration >= 10 * MS
    ]
    if elapsed_only:
        if sample.elapsed >= 10 * MS:
            return UNKNOWN
    else:
        cpu = sample.cpu
        if type(cpu) is not int or not 0 <= cpu <= sample.elapsed + MS:
            return UNKNOWN
        if cpu >= 18 * MS:
            hits.append("cpu")
        if sample.elapsed - cpu >= 10 * MS:
            hits.append("wait")
    if sum(times) <= PERIOD:
        return "sham" if not hits else UNKNOWN
    return hits[0] if len(hits) == 1 else UNKNOWN

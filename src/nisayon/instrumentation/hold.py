"""Offline resolution and trajectory bounds for a scalar continuous hold.

All inputs are conditional. The caller must justify the motion, timing and
error bounds. No probability model or deployment decision is supplied.
"""

from __future__ import annotations

import hashlib
from fractions import Fraction
from typing import NamedTuple

from nisayon.engine.io import canonical_bytes, decode_json, digest
from nisayon.qualification.models import fields, identifier, label

from .clocks import integer
from .repeatability import IDENTITY_FIELDS, MAX_PACKET_BYTES, _rational, _sha

MAX_SLOTS = 4096
_UNAVAILABLE = (
    "missing",
    "unmeasured",
    "occluded",
    "sensor_invalid",
    "out_of_distribution",
    "abstained",
)


class _Sample(NamedTuple):
    slot: int
    start: int
    end: int
    lower: int
    upper: int


def _resolution(windows, duration, lost, rate, radius, margin, limit):
    """Maximize distance to a surviving measurement, including both edges."""
    n = len(windows)

    # Witness times use the left edge of every window before the hole
    # and the right edge afterwards. Slots [cut, cut + lost) are absent.
    def holes():
        yield 2 * windows[lost][1], 0, 0
        for i in range(1, n - lost):
            a, b = windows[i - 1][0], windows[i + lost][1]
            yield b - a, a + b, i
        yield 2 * (duration - windows[n - lost - 1][0]), 2 * duration, n - lost

    diameter, twice_time, cut = max(holes(), key=lambda hole: hole[0])
    distance = Fraction(diameter, 2)
    width = 2 * radius + rate * distance
    # Vary one recording requirement at a time. Even an exact measurement
    # cannot compensate for some gaps, and vice versa.
    sensor_room = margin - rate * distance
    sampling_room = margin - 2 * radius
    max_distance = None
    if sampling_room >= 0:
        feasible = sampling_room / rate if rate else Fraction(duration)
        max_distance = _rational(min(Fraction(duration), feasible))
    return {
        "meets_resolution": width <= margin,
        "max_indistinguishable_peak_difference": _rational(width),
        "largest_peak_consistent_with_a_pass": _rational(limit + width),
        "worst_distance_ns": _rational(distance),
        "max_distance_ns_for_resolution": max_distance,
        "max_reading_error_for_resolution": _rational(sensor_room / 2)
        if sensor_room >= 0
        else None,
        "witness": {
            "peak_at_ns": _rational(Fraction(twice_time, 2)),
            "lost_slots": list(range(cut, cut + lost)),
            "use_window_start_before_slot": cut,
            "use_window_end_from_slot": cut + lost,
            "constant_reading": limit + radius,
            "compliant_peak": limit,
            "alternative_peak": _rational(limit + width),
        },
    }


def _prefix(rows: list[_Sample], speed: int, scale: int) -> tuple[list[int], list[int]]:
    """Earliest feasible time of each sample and rising cone intercept.

    Coordinates are time * speed and error * scale, so slopes are one.
    Given feasible earlier times x_i, feasibility of the next time x
    requires x >= x_i + max(lower_i - upper, lower - upper_i).
    Running maxima enforce all those inequalities, including distant pairs.
    """
    times: list[int] = []
    intercepts: list[int] = []
    fall = 0
    for row in rows:
        low, high = row.lower * scale, row.upper * scale
        t = row.start * speed
        if times:
            t = max(t, fall - high, low - intercepts[-1])
        if t > row.end * speed:
            raise ValueError(f"no compatible history through slot {row.slot}")
        fall = max(fall, t + low)
        intercepts.append(min(intercepts[-1], high - t) if times else high - t)
        times.append(t)
    return times, intercepts


def _peaks(rows: list[_Sample], duration: int, rate: Fraction) -> dict:
    """Tight bounds and a common choice of timestamps attaining both."""
    speed, scale = rate.numerator, rate.denominator
    span = duration * speed
    early, rising = _prefix(rows, speed, scale)
    # Reversing time gives the latest feasible suffix. Combining it with
    # the earliest prefix only widens distances across a cut.
    reverse = [s._replace(start=duration - s.end, end=duration - s.start) for s in reversed(rows)]
    backwards, falling = _prefix(reverse, speed, scale)
    late = [span - x for x in reversed(backwards)]
    n = len(rows)

    def peaks():
        # Doubled coordinates retain half-tick cone intersections exactly.
        yield 2 * (falling[-1] + span), 0, 0
        for i in range(1, n):
            left, right = rising[i - 1], falling[n - i - 1] + span
            t = max(2 * early[i - 1], min(right - left, 2 * late[i]))
            yield min(2 * left + t, 2 * right - t), t, i
        yield 2 * (rising[-1] + span), 2 * span, n

    height, time, cut = max(peaks(), key=lambda peak: peak[0])
    # At zero speed the interval test above is the intersection of all
    # value bounds. Any permitted times give that same constant range.
    times = (
        [Fraction(t, speed) for t in early[:cut] + late[cut:]]
        if speed
        else [Fraction(s.start) for s in rows]
    )
    return {
        "minimum": _rational(Fraction(max(s.lower for s in rows))),
        "maximum": _rational(Fraction(height, 2 * scale)),
        "peak_at_ns": _rational(Fraction(time, 2 * speed) if speed else Fraction(0)),
        "sample_times_ns": {str(s.slot): _rational(t) for s, t in zip(rows, times, strict=True)},
    }


def _read(raw, contract_hash, capture_hash):
    if not isinstance(raw, bytes) or len(raw) > MAX_PACKET_BYTES:
        raise ValueError("expected at most 2 MiB of immutable hold evidence")
    _sha(contract_hash)
    _sha(capture_hash)
    if hashlib.sha256(raw).hexdigest() != capture_hash:
        raise ValueError("capture pin mismatch")
    packet = fields(decode_json(raw), {"schema", "contract", "capture"})
    if packet["schema"] != "nisayon.instrumentation.hold_input.v1":
        raise ValueError("unsupported hold input")
    c = fields(
        packet["contract"],
        {
            "hold_id",
            "protocol_sha256",
            "configuration_sha256",
            "measurement_identity",
            "rate_evidence_sha256",
            "clock_evidence_sha256",
            "duration_ns",
            "max_change",
            "per_ns",
            "reading_error",
            "tolerance",
            "resolution",
            "windows_ns",
            "max_missing",
        },
    )
    if digest(c) != contract_hash:
        raise ValueError("contract pin mismatch")
    identifier(c["hold_id"])
    for key in (
        "protocol_sha256",
        "configuration_sha256",
        "rate_evidence_sha256",
        "clock_evidence_sha256",
    ):
        _sha(c[key])
    identity = fields(c["measurement_identity"], IDENTITY_FIELDS)
    for key in ("measurand", "unit", "frame", "method"):
        label(identity[key], key)
    _sha(identity["calibration_sha256"])
    duration = integer(c["duration_ns"], "duration_ns", 1)
    integer(c["max_change"], "max_change")
    integer(c["per_ns"], "per_ns", 1)
    integer(c["reading_error"], "reading_error")
    integer(c["resolution"], "resolution", 0, integer(c["tolerance"], "tolerance"))
    windows = c["windows_ns"]
    if not isinstance(windows, list) or not 1 <= len(windows) <= MAX_SLOTS:
        raise ValueError(f"expected 1 to {MAX_SLOTS} slots")
    integer(c["max_missing"], "max_missing", 0, len(windows) - 1)
    last = -1
    for pair in windows:
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("expected two window endpoints")
        start = integer(pair[0], "ordered disjoint window start", last + 1, duration)
        last = integer(pair[1], "window end", start, duration)
    return c, packet["capture"]


def _samples(capture, contract_hash, contract):
    binding = {"hold_id", "configuration_sha256", "measurement_identity"}
    fields(capture, {"origin", "contract_sha256", "attempts"} | binding)
    if capture["origin"] not in ("recorded", "exposed_control"):
        raise ValueError("unknown origin")
    if capture["contract_sha256"] != contract_hash:
        raise ValueError("attempts belong to a different contract")
    if any(capture[key] != contract[key] for key in binding):
        raise ValueError("hold, applied configuration or measurement identity differs")
    windows, radius = contract["windows_ns"], contract["reading_error"]
    attempts = capture["attempts"]
    if not isinstance(attempts, list) or len(attempts) != len(windows):
        raise ValueError("account for every slot including unavailable readings")
    rows, unavailable, seen = [], {}, set()
    for i, item in enumerate(attempts):
        fields(item, {"slot", "status", "time_ns", "value", "raw_sha256"})
        integer(item["slot"], "assigned slot", i, i)
        source = item["raw_sha256"]
        if source is not None:
            _sha(source)
            if source in seen:
                raise ValueError("repeated source slice")
            seen.add(source)
        times = item["time_ns"]
        if item["status"] == "observed":
            if source is None:
                raise ValueError("missing reading source")
            if not isinstance(times, list) or len(times) != 2:
                raise ValueError(f"missing time bounds at slot {i}")
            start = integer(times[0], f"slot {i} lower time", *windows[i])
            end = integer(times[1], f"slot {i} upper time", start, windows[i][1])
            value = integer(item["value"], "reading")
            rows.append(_Sample(i, start, end, max(0, value - radius), value + radius))
        elif item["status"] in _UNAVAILABLE and item["value"] is None and times is None:
            unavailable[str(i)] = item["status"]
        else:
            raise ValueError("unknown status or non-null reading on unavailable slot")
    return rows, unavailable


def audit_hold(raw: bytes, *, contract_sha256: str, capture_sha256: str) -> dict:
    """Check a fixed plan and optional recorded hold against independent pins."""
    c, capture = _read(raw, contract_sha256, capture_sha256)
    limit, radius, lost = c["tolerance"], c["reading_error"], c["max_missing"]
    duration, windows = c["duration_ns"], c["windows_ns"]
    rate = Fraction(c["max_change"], c["per_ns"])
    plan = _resolution(windows, duration, lost, rate, radius, c["resolution"], limit)
    report = {
        "schema": "nisayon.instrumentation.hold_audit.v1",
        "hold_id": c["hold_id"],
        "contract_sha256": contract_sha256,
        "raw_sha256": capture_sha256,
        "measurement_identity": c["measurement_identity"],
        "duration_ns": duration,
        "tolerance": limit,
        "resolution": c["resolution"],
        "planned": len(windows),
        "plan": plan,
        "physical_decision": "unresolved",
        "scope": "Conditional scalar hold only. No calibration, sampling independence or deployment finding.",
    }
    if capture is None:
        report.update(
            origin="plan_only",
            status="plan_sufficient" if plan["meets_resolution"] else "plan_insufficient",
        )
        return report
    rows, missing = _samples(capture, contract_sha256, c)
    report.update(origin=capture["origin"], observed=len(rows), unavailable=missing, peak=None)
    if not rows:
        report.update(status="unresolved", reason="no_observations")
        return report
    try:
        peak = _peaks(rows, duration, rate)
    except ValueError as exc:
        report.update(status="invalid", reason="inconsistent_history", errors=[str(exc)])
        return report
    report["peak"] = peak
    if peak["minimum"]["numerator"] > limit * peak["minimum"]["denominator"]:
        report.update(status="violated", reason="every_history_exceeds_limit")
    elif len(missing) > lost:
        report.update(status="unresolved", reason="missing_budget_exceeded")
    elif peak["maximum"]["numerator"] <= limit * peak["maximum"]["denominator"]:
        report.update(status="within_declared_bounds", reason="all_histories_within_limit")
    else:
        report.update(status="unresolved", reason="opposing_histories")
    return report


def verify_hold(raw: bytes, report: bytes, *, contract_sha256: str, capture_sha256: str) -> dict:
    """Recompute from original bytes and compare every reported field."""
    if not isinstance(report, bytes) or len(report) > MAX_PACKET_BYTES:
        raise ValueError("expected at most 2 MiB of immutable report bytes")
    result = audit_hold(raw, contract_sha256=contract_sha256, capture_sha256=capture_sha256)
    if canonical_bytes(decode_json(report)) != canonical_bytes(result):
        raise ValueError("report does not follow from the evidence")
    return result

"""Bounded, offline audit of the official UR recorder's space-delimited CSV.

This does not connect to a robot, resample a stream, infer contact force from
motor current, or treat receipt time as acquisition time. Original bytes remain
the record. A gap is a measured interval, not a guessed number of lost packets.
"""

from __future__ import annotations

import csv
import hashlib
import io
import re
from decimal import Decimal
from fractions import Fraction

from .clocks import integer

MAX_BYTES = 32 * 1024 * 1024
MAX_ROWS = 250_000
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?\Z")


def _number(token: str) -> Decimal:
    if len(token) > 64 or not NUMBER.fullmatch(token):
        raise ValueError("invalid_finite_decimal")
    value = Decimal(token)
    magnitude = value.copy_abs()
    if magnitude > Decimal("1e100") or (value and magnitude < Decimal("1e-100")):
        raise ValueError("decimal_outside_supported_range")
    return value


def _bounds(value: Fraction) -> dict:
    return {
        "lower_ns": value.numerator // value.denominator,
        "upper_ns": -(-value.numerator // value.denominator),
    }


def audit_rtde_csv(
    raw: bytes, *, period_ns: int, tolerance_ns: int, required_fields: tuple[str, ...] = ()
) -> dict:
    """Check a captured prefix against explicit sample-interval requirements.

    Period and tolerance come from the experiment contract, not a product's advertised
    maximum. Timestamp is seconds since controller startup, in the controller clock.
    Even a gap-free prefix cannot establish capture completeness or a task outcome.
    """
    integer(period_ns, "period_ns", 1)
    integer(tolerance_ns, "tolerance_ns", 0, period_ns - 1)
    if (
        not isinstance(required_fields, tuple)
        or len(required_fields) > 255
        or any(
            not isinstance(f, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", f)
            for f in required_fields
        )
        or len(set(required_fields)) != len(required_fields)
    ):
        raise ValueError("invalid_required_fields")
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
        raise ValueError("capture exceeds 32 MiB or is not immutable bytes")
    result = {
        "schema": "nisayon.instrumentation.rtde_audit.v1",
        "raw_sha256": hashlib.sha256(raw).hexdigest(),
        "bytes": len(raw),
        "rows": 0,
        "period_ns": period_ns,
        "tolerance_ns": tolerance_ns,
        "fields": [],
        "first_time": None,
        "last_time": None,
        "interval_violations": [],
        "errors": [],
        "capture_completeness": "unresolved",
        "physical_decision": "unresolved",
        "scope": "Offline controller-clock CSV prefix; no camera synchronization, force calibration or independent task truth",
    }
    previous = None
    violation_count = 0
    try:
        rows = csv.reader(io.StringIO(raw.decode("utf-8")), delimiter=" ", strict=True)
        header = next(rows, [])
        if (
            not header
            or len(header) > 256
            or len(set(header)) != len(header)
            or any(not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", f) for f in header)
        ):
            raise ValueError("invalid_or_duplicate_header")
        result["fields"] = header
        if not {"timestamp", *required_fields}.issubset(header):
            raise ValueError("missing_required_fields")
        timestamp_index = header.index("timestamp")
        for row_index, row in enumerate(rows):
            if row_index >= MAX_ROWS:
                raise ValueError("row_limit_exceeded")
            if len(row) != len(header):
                raise ValueError("incomplete_or_extra_columns")
            values = [_number(t) for t in row]
            exact_ns = Fraction(values[timestamp_index]) * 10**9
            if not 0 <= exact_ns <= 2**63 - 1:
                raise ValueError("timestamp_outside_supported_range")
            stamp = exact_ns
            if previous is not None:
                delta = stamp - previous
                if delta <= 0:
                    raise ValueError("clock_reset_duplicate_or_reordered_sample")
                if abs(delta - period_ns) > tolerance_ns:
                    # Retain a bounded diagnostic prefix and an exact total count.
                    if len(result["interval_violations"]) < 100:
                        result["interval_violations"].append({"row": row_index, **_bounds(delta)})
                    violation_count += 1
            else:
                result["first_time"] = _bounds(stamp)
            result["rows"] += 1
            result["last_time"] = _bounds(stamp)
            previous = stamp
        if result["rows"] < 2:
            raise ValueError("at_least_two_samples_required")
    except (ValueError, UnicodeError, csv.Error) as exc:
        result["errors"].append(str(exc))
    result["interval_violation_count"] = violation_count if previous is not None else 0
    result["status"] = (
        "invalid"
        if result["errors"]
        else "violated"
        if result["interval_violation_count"]
        else "within_declared_interval"
    )
    return result

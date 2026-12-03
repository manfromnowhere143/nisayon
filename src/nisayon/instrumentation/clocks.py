"""Set-membership affine clock calibration with exact rational arithmetic.

Each marker binds ONE shared event in two clock domains. Network arrival times
alone are not shared-event markers. The guarantee is conditional on honest
marker bounds, a constant affine relation and the declared oscillator-rate bound.
No residual-fitting procedure can verify those physical premises.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from nisayon.engine.io import digest

MAX_NS = 2**63 - 1


def integer(value: object, name: str, lower: int = 0, upper: int = MAX_NS) -> int:
    if type(value) is not int or not lower <= value <= upper:
        raise ValueError(f"{name}: expected integer in [{lower}, {upper}]")
    return value


@dataclass(frozen=True)
class Marker:
    source_ns: int
    target_lower_ns: int
    target_upper_ns: int
    evidence_sha256: str

    def __post_init__(self):
        integer(self.source_ns, "source_ns")
        integer(self.target_lower_ns, "target_lower_ns")
        integer(self.target_upper_ns, "target_upper_ns", self.target_lower_ns)
        if (
            not isinstance(self.evidence_sha256, str)
            or len(self.evidence_sha256) != 64
            or any(c not in "0123456789abcdef" for c in self.evidence_sha256)
        ):
            raise ValueError("marker requires a lowercase SHA-256 of retained evidence")


Point = tuple[Fraction, Fraction]  # slope, offset around centered origins


def _clip(polygon: tuple[Point, ...], a: int, b: int, c: int) -> tuple[Point, ...]:
    """Intersect a closed convex set with a * slope + b * offset <= c."""
    result = []
    for p, q in zip(polygon, polygon[1:] + polygon[:1], strict=True):
        fp, fq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if fp <= 0:
            result.append(p)
        if (fp < 0 < fq) or (fq < 0 < fp):
            t = fp / (fp - fq)
            result.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return tuple(dict.fromkeys(result))


@dataclass(frozen=True)
class ClockFit:
    source_clock: str
    target_clock: str
    source_origin_ns: int
    target_origin_ns: int
    valid_from_ns: int
    valid_until_ns: int
    vertices: tuple[Point, ...]
    calibration_sha256: str

    def map_interval(self, lower_ns: int, upper_ns: int) -> tuple[int, int]:
        """Outward-rounded target bounds; never silently extrapolate."""
        integer(lower_ns, "lower_ns", self.valid_from_ns, self.valid_until_ns)
        integer(upper_ns, "upper_ns", lower_ns, self.valid_until_ns)
        values = [
            self.target_origin_ns + offset + slope * (t - self.source_origin_ns)
            for slope, offset in self.vertices
            for t in (lower_ns, upper_ns)
        ]
        lo, hi = min(values), max(values)
        return lo.numerator // lo.denominator, -(-hi.numerator // hi.denominator)


def fit_clock(
    markers: tuple[Marker, ...], *, source_clock: str, target_clock: str, max_drift_ppb: int
) -> ClockFit:
    """Retain every affine model consistent with all markers and rate bounds.

    The rate bound is supplied from calibration/specification, never estimated from
    network jitter. Disagreeing markers cause refusal; none are discarded as outliers.
    At most 64 markers bound computational work. Clock IDs must include reset/session
    identity. Mapping is allowed only within the marker time span.
    """
    if (
        not isinstance(source_clock, str)
        or not isinstance(target_clock, str)
        or not source_clock.strip()
        or not target_clock.strip()
        or source_clock == target_clock
        or max(len(source_clock), len(target_clock)) > 256
    ):
        raise ValueError("distinct, nonempty source and target clock IDs required")
    integer(max_drift_ppb, "max_drift_ppb", 0, 999_999_999)
    if not isinstance(markers, tuple) or not 2 <= len(markers) <= 64:
        raise ValueError("provide 2 to 64 immutable shared-event markers")
    if any(not isinstance(m, Marker) for m in markers):
        raise ValueError("unsupported marker")
    ordered = sorted(markers, key=lambda m: m.source_ns)
    if len({m.source_ns for m in ordered}) != len(ordered):
        raise ValueError("duplicate source marker times")
    x0, y0 = ordered[0].source_ns, ordered[0].target_lower_ns
    width = ordered[0].target_upper_ns - y0
    low, high = 1 - Fraction(max_drift_ppb, 10**9), 1 + Fraction(max_drift_ppb, 10**9)
    polygon = tuple(
        dict.fromkeys(
            (
                (low, Fraction(0)),
                (high, Fraction(0)),
                (high, Fraction(width)),
                (low, Fraction(width)),
            )
        )
    )
    for marker in ordered:
        dx = marker.source_ns - x0
        polygon = _clip(polygon, dx, 1, marker.target_upper_ns - y0)
        polygon = _clip(polygon, -dx, -1, y0 - marker.target_lower_ns)
        if not polygon:
            raise ValueError("inconsistent_clock_markers_or_rate_bound")
    identity = digest(
        {
            "method": "nisayon.affine_clock_set.v1",
            "source_clock": source_clock,
            "target_clock": target_clock,
            "max_drift_ppb": max_drift_ppb,
            "markers": [vars(m) for m in ordered],
        }
    )
    return ClockFit(
        source_clock, target_clock, x0, y0, x0, ordered[-1].source_ns, polygon, identity
    )

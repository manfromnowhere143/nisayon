"""Backend-neutral bounded observations and conservative scalar comparison.

Bounds are supplied by a separately qualified measurement procedure. They are
not fabricated from model confidence or interpreted as a statistical interval.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction


def _finite(value: object) -> bool:
    # Python integers are exact and finite; converting them to float can overflow.
    return type(value) is int or (type(value) is float and math.isfinite(value))


@dataclass(frozen=True)
class BoundedObservation:
    measurand: str
    unit: str
    frame: str
    lower: int | float | None
    upper: int | float | None
    method: str
    calibration_sha256: str
    raw_sha256: str
    status: str = "observed"

    def __post_init__(self):
        if self.status not in {
            "observed",
            "missing",
            "unmeasured",
            "occluded",
            "sensor_invalid",
            "out_of_distribution",
            "abstained",
        }:
            raise ValueError("unknown observation status")
        for label in (self.measurand, self.unit, self.frame, self.method):
            if not isinstance(label, str) or not label.strip() or len(label) > 256:
                raise ValueError("nonempty, bounded observation metadata required")
        if self.lower is None and self.upper is None and self.status != "observed":
            pass
        else:
            if not all(_finite(v) for v in (self.lower, self.upper)):
                raise ValueError("finite bounds required without boolean coercion")
            if self.lower > self.upper:
                raise ValueError("reversed observation bounds")
        for sha in (self.calibration_sha256, self.raw_sha256):
            if (
                not isinstance(sha, str)
                or len(sha) != 64
                or any(c not in "0123456789abcdef" for c in sha)
            ):
                raise ValueError("calibration and raw SHA-256 required")


def compare_upper_bound(
    observation: BoundedObservation, *, maximum: float, measurand: str, unit: str, frame: str
) -> str:
    """Return supported/rejected/unresolved for one inclusive measured limit.

    This does not accept a robot, promote a perception model or assert population
    coverage. Missing/occluded data are not a zero displacement or a successful grasp.
    """
    if not _finite(maximum):
        raise ValueError("finite maximum required")
    if (observation.measurand, observation.unit, observation.frame) != (measurand, unit, frame):
        raise ValueError("measurement_semantics_mismatch")
    if observation.status != "observed":
        return "unresolved"
    if Fraction(observation.upper) <= Fraction(maximum):
        return "supported"
    if Fraction(observation.lower) > Fraction(maximum):
        return "rejected"
    return "unresolved"

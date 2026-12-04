"""Independent scalar geometry and exact comparisons for bounded references."""

from __future__ import annotations

import math
from fractions import Fraction

import numpy as np


def finite_array(value, shape=None):
    raw = np.asarray(value)
    if raw.dtype.kind not in "fiu" or raw.dtype.kind == "b":
        raise ValueError("real numeric array required")
    result = np.asarray(raw, dtype=np.float64)
    if not np.isfinite(result).all() or (shape is not None and result.shape != shape):
        raise ValueError("finite array with declared shape required")
    return result


def project_brown(points, intrinsics, distortion):
    """OpenCV coefficient order; no native projection routine is called."""
    p = finite_array(points)
    k = finite_array(intrinsics, (3, 3))
    d = finite_array(distortion).reshape(-1)
    if p.ndim != 2 or p.shape[1] != 3 or np.any(p[:, 2] <= 0):
        raise ValueError("positive-depth Nx3 points required")
    if len(d) not in {4, 5, 8, 12} or k[0, 0] <= 0 or k[1, 1] <= 0:
        raise ValueError("supported Brown model and positive focal lengths required")
    if not np.array_equal(k[2], [0, 0, 1]) or k[0, 1] != 0 or k[1, 0] != 0:
        raise ValueError("zero-skew camera required")
    padded = [*d, *([0.0] * (12 - len(d)))]
    k1, k2, p1, p2, k3, k4, k5, k6, s1, s2, s3, s4 = padded
    output = []
    for px, py, pz in p:
        x, y = float(px / pz), float(py / pz)
        r2 = math.fsum([x * x, y * y])
        numerator = math.fsum([1.0, k1 * r2, k2 * r2**2, k3 * r2**3])
        denominator = math.fsum([1.0, k4 * r2, k5 * r2**2, k6 * r2**3])
        if abs(denominator) < 1e-12:
            raise ValueError("rational projection pole")
        radial = numerator / denominator
        xd = math.fsum([x * radial, 2 * p1 * x * y, p2 * (r2 + 2 * x * x), s1 * r2, s2 * r2**2])
        yd = math.fsum([y * radial, p1 * (r2 + 2 * y * y), 2 * p2 * x * y, s3 * r2, s4 * r2**2])
        output.append([k[0, 0] * xd + k[0, 2], k[1, 1] * yd + k[1, 2]])
    return finite_array(output)


def transport_intrinsics(intrinsics, *, scale, offset):
    """Transport a fixed optical model through explicit u'=s*u+b coordinates.

    Offsets must include the image library's pixel-center convention. This is
    not optical recalibration; it says nothing about refocus, stabilization,
    rolling shutter, an undocumented crop or the physical image producer.
    """
    k = finite_array(intrinsics, (3, 3))
    s = finite_array(scale, (2,))
    b = finite_array(offset, (2,))
    if np.any(s <= 0) or not np.array_equal(k[2], [0, 0, 1]):
        raise ValueError("positive axis scales and homogeneous intrinsics required")
    h = np.array([[s[0], 0, b[0]], [0, s[1], b[1]], [0, 0, 1]])
    return h @ k


def metric_box_check(estimate, lower, upper, maximum_error):
    """Exact finite-box comparison, conditional on a justified metric reference.

    No probabilistic coverage, sample independence or physical truth is inferred.
    Missing references remain unresolved. Cartesian boxes may be conservative
    when physical errors are correlated; their validity is an external premise.
    """
    estimate = finite_array(estimate, (3,))
    if type(maximum_error) not in {float, int} or not math.isfinite(maximum_error):
        raise ValueError("finite real error tolerance required")
    if maximum_error < 0:
        raise ValueError("nonnegative error tolerance required")
    if lower is None or upper is None:
        if lower is not None or upper is not None:
            raise ValueError("both reference bounds must be present or absent")
        return {"status": "unresolved", "reason": "independent_metric_reference_unavailable"}
    lower, upper = finite_array(lower, (3,)), finite_array(upper, (3,))
    if np.any(lower > upper):
        raise ValueError("reversed reference bounds")
    lo2, hi2 = Fraction(0), Fraction(0)
    for x, lo, hi in zip(estimate, lower, upper, strict=True):
        a, b = Fraction(float(x)) - Fraction(float(hi)), Fraction(float(x)) - Fraction(float(lo))
        lo2 += 0 if a <= 0 <= b else min(a * a, b * b)
        hi2 += max(a * a, b * b)
    limit2 = Fraction(maximum_error) ** 2
    return {
        "status": "supported" if hi2 <= limit2 else "rejected" if lo2 > limit2 else "unresolved",
        "lower_squared_error": [lo2.numerator, lo2.denominator],
        "upper_squared_error": [hi2.numerator, hi2.denominator],
        "maximum_squared_error": [limit2.numerator, limit2.denominator],
        "scope": "declared finite reference box only",
    }

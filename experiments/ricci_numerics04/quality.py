"""Solver-independent floating-point diagnostics in the producer's units.

These checks are deliberately separate from solver statuses. They are numerical
diagnostics, not interval certificates or evidence of physical feasibility.
"""

import math
from dataclasses import dataclass

import numpy as np


def mv(matrix, vector):
    return np.array(
        [math.fsum(float(a) * float(b) for a, b in zip(row, vector, strict=True)) for row in matrix]
    )


@dataclass(frozen=True)
class Problem:
    P: np.ndarray
    q: np.ndarray
    A: np.ndarray
    lower: np.ndarray
    upper: np.ndarray
    tolerances: np.ndarray
    warm_x: np.ndarray

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as data:
            answer = cls(**{k: data[k].copy() for k in cls.__dataclass_fields__})
        answer.validate()
        return answer

    def validate(self):
        n, m = self.q.size, self.lower.size
        if (
            self.q.shape != (n,)
            or self.P.shape != (n, n)
            or self.A.shape != (m, n)
            or self.upper.shape != (m,)
            or self.tolerances.shape != (m,)
            or self.lower.shape != (m,)
            or self.warm_x.shape not in ((0,), (n,))
            or not n
            or not m
        ):
            raise ValueError("QP shapes differ")
        if not all(
            np.isfinite(a).all() for a in (self.P, self.q, self.A, self.tolerances, self.warm_x)
        ):
            raise ValueError("nonfinite coefficient")
        if (
            np.isnan(self.lower).any()
            or np.isnan(self.upper).any()
            or np.isposinf(self.lower).any()
            or np.isneginf(self.upper).any()
            or (self.lower > self.upper).any()
            or (self.tolerances <= 0).any()
        ):
            raise ValueError("invalid bounds or tolerances")
        if not np.array_equal(self.P, self.P.T):
            raise ValueError("asymmetric objective")
        np.linalg.cholesky(self.P)

    def split(self):
        equal = np.isfinite(self.lower) & (self.lower == self.upper)
        return equal, ~equal


def assess(problem, x, y):
    """Check signed row duals: positive at upper bounds, negative at lower."""
    x, y = np.asarray(x), np.asarray(y)
    if x.shape != problem.q.shape or not np.isfinite(x).all():
        return {"finite_primal": False, "original_constraints_pass": False, "quality_pass": False}
    ax, px = mv(problem.A, x), mv(problem.P, x)
    violation = np.maximum(0, np.maximum(problem.lower - ax, ax - problem.upper))
    normalized = violation / problem.tolerances
    objective = math.fsum(
        [0.5 * float(a) * float(b) for a, b in zip(x, px, strict=True)]
        + [float(a) * float(b) for a, b in zip(problem.q, x, strict=True)]
    )
    result = {
        "finite_primal": True,
        "objective": objective,
        "max_normalized_violation": float(max(normalized)),
        "worst_row": int(np.argmax(normalized)),
        "original_constraints_pass": bool(max(normalized) <= 1),
        "quality_pass": False,
    }
    if y.shape != problem.lower.shape or not np.isfinite(y).all():
        return result | {"finite_dual": False}
    aty = mv(problem.A.T, y)
    stationarity = np.array([math.fsum(row) for row in zip(px, problem.q, aty, strict=True)])
    stationarity_abs = float(max(abs(stationarity)))
    stationarity_scale = max(
        1.0, float(max(abs(px))), float(max(abs(problem.q))), float(max(abs(aty)))
    )
    bad_sign = max(
        [0.0]
        + [
            float(abs(v))
            for v, lo, hi in zip(y, problem.lower, problem.upper, strict=True)
            if (v > 0 and not math.isfinite(hi)) or (v < 0 and not math.isfinite(lo))
        ]
    )
    products = [
        float(v * ((hi if v > 0 else lo) - a))
        for v, lo, hi, a in zip(y, problem.lower, problem.upper, ax, strict=True)
        if v != 0 and math.isfinite(hi if v > 0 else lo)
    ]
    complementarity_abs = math.fsum(abs(v) for v in products)
    complementarity_rel = complementarity_abs / max(1.0, abs(objective))
    stationarity_rel = stationarity_abs / stationarity_scale
    result.update(
        finite_dual=True,
        stationarity_abs=stationarity_abs,
        stationarity_rel=stationarity_rel,
        dual_sign_violation=bad_sign,
        complementarity_abs=complementarity_abs,
        complementarity_rel=complementarity_rel,
        quality_pass=bool(
            result["original_constraints_pass"]
            and bad_sign <= 1e-9
            and stationarity_rel <= 1e-7
            and complementarity_rel <= 1e-7
        ),
    )
    return result

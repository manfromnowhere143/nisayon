"""PIQP research bridge for the frozen Brain 01 controller interface.

The original controller still checks its own row, torque and dynamics tolerances.
This adapter grants no actuation authority. PIQP initializes cold; the inherited
primal warm-start call is validated but does not alter PIQP's initialization.
"""

from types import SimpleNamespace

import numpy as np
import piqp


class NumericalSetupError(Exception):
    pass


class NumericalSolver:
    def __init__(self):
        if piqp.__version__ != "0.8.1":
            raise NumericalSetupError("PIQP 0.8.1 required")
        self.solver = piqp.DenseSolver()
        self.n = None

    def setup(self, *, P, q, A, l, u, verbose, eps_abs, eps_rel, max_iter, polishing):  # noqa: E741
        if (verbose, eps_abs, eps_rel, max_iter, polishing) != (False, 1e-5, 1e-5, 2000, True):
            raise NumericalSetupError("unexpected producer settings")
        equal = np.isfinite(l) & (l == u)
        self.n = len(q)
        s = self.solver.settings
        s.eps_abs = s.eps_rel = s.eps_duality_gap_abs = s.eps_duality_gap_rel = 1e-9
        s.max_iter = 250
        matrix = A.toarray()
        self.solver.setup(
            P.toarray(), q, matrix[equal], l[equal], matrix[~equal], l[~equal], u[~equal]
        )

    def warm_start(self, *, x):
        if np.asarray(x).shape != (self.n,) or not np.isfinite(x).all():
            raise NumericalSetupError("invalid inherited primal point")

    def solve(self, *, raise_error=False):
        if raise_error or self.n is None:
            raise NumericalSetupError("unexpected solve invocation")
        status = self.solver.solve()
        result = self.solver.result
        return SimpleNamespace(
            x=result.x.copy(),
            info=SimpleNamespace(
                status=f"PIQP 0.8.1: {status}",
                status_val=1 if status == piqp.Status.PIQP_SOLVED else 0,
                iter=result.info.iter,
            ),
        )

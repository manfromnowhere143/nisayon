"""Direct pinned bindings. No generic wrapper or constraint relaxation.

Cold construction is common to every solve, matching the current controller.
Only OSQP and DAQP accept the original controller's previous primal point here.
Other methods use their native initialization. Setup reuse is a separate study.
"""

import time
from dataclasses import dataclass

import numpy as np
from scipy import sparse

METHODS = (
    "osqp_original_settings",
    "osqp_strict",
    "piqp_dense",
    "proxqp_dense",
    "daqp_dense",
    "clarabel_sparse",
)


@dataclass
class Solution:
    x: np.ndarray
    y: np.ndarray
    status: str
    success: bool
    iterations: int
    setup_s: float
    solve_s: float
    total_s: float


def solve(problem, method):
    start = time.perf_counter()
    p = problem
    equal, unequal = p.split()
    if method.startswith("osqp_"):
        import osqp

        solver = osqp.OSQP()
        strict = method == "osqp_strict"
        solver.setup(
            P=sparse.csc_matrix(p.P),
            q=p.q,
            A=sparse.csc_matrix(p.A),
            l=p.lower,
            u=p.upper,
            verbose=False,
            polishing=True,
            eps_abs=1e-9 if strict else 1e-5,
            eps_rel=1e-9 if strict else 1e-5,
            max_iter=20000 if strict else 2000,
        )
        if p.warm_x.size:
            solver.warm_start(x=p.warm_x)
        setup = time.perf_counter()
        r = solver.solve()
        x, y, status = r.x, r.y, r.info.status
        success, iterations = r.info.status_val in (1, 2), r.info.iter
    elif method == "piqp_dense":
        import piqp

        solver = piqp.DenseSolver()
        s = solver.settings
        s.eps_abs = s.eps_rel = s.eps_duality_gap_abs = s.eps_duality_gap_rel = 1e-9
        s.max_iter = 250
        solver.setup(
            p.P, p.q, p.A[equal], p.lower[equal], p.A[unequal], p.lower[unequal], p.upper[unequal]
        )
        setup = time.perf_counter()
        status = str(solver.solve())
        r = solver.result
        x, y = r.x.copy(), np.zeros(len(p.lower))
        y[equal], y[unequal] = r.y, r.z_u - r.z_l
        success, iterations = status == "Status.PIQP_SOLVED", r.info.iter
    elif method == "proxqp_dense":
        import proxsuite

        solver = proxsuite.proxqp.dense.QP(len(p.q), int(sum(equal)), int(sum(unequal)))
        s = solver.settings
        s.eps_abs = s.eps_rel = s.eps_duality_gap_abs = s.eps_duality_gap_rel = 1e-9
        s.check_duality_gap = True
        s.eps_primal_inf = s.eps_dual_inf = 1e-9
        s.max_iter = 20000
        solver.init(
            p.P, p.q, p.A[equal], p.lower[equal], p.A[unequal], p.lower[unequal], p.upper[unequal]
        )
        setup = time.perf_counter()
        solver.solve()
        r = solver.results
        x, y = r.x.copy(), np.zeros(len(p.lower))
        y[equal], y[unequal] = r.y, r.z
        status = str(r.info.status)
        success, iterations = status == "QPSolverOutput.PROXQP_SOLVED", r.info.iter
    elif method == "daqp_dense":
        import daqp

        sense = np.where(equal, 5, 0).astype(np.int32)
        kwargs = {"primal_start": p.warm_x} if p.warm_x.size else {}
        setup = time.perf_counter()
        x, _, code, info = daqp.solve(
            p.P,
            p.q,
            p.A,
            p.upper,
            p.lower,
            sense,
            primal_tol=1e-9,
            dual_tol=1e-9,
            iter_limit=20000,
            **kwargs,
        )
        y, status, success, iterations = info["lam"], str(code), code == 1, info["iterations"]
        # Native setup is included in this binding's solve call. Total is comparable;
        # the Python split must not be interpreted as DAQP's internal setup cost.
    elif method == "clarabel_sparse":
        import clarabel

        up = unequal & np.isfinite(p.upper)
        lo = unequal & np.isfinite(p.lower)
        matrix = sparse.csc_matrix(np.vstack((p.A[equal], p.A[up], -p.A[lo])))
        bound = np.r_[p.lower[equal], p.upper[up], -p.lower[lo]]
        cones = [
            clarabel.ZeroConeT(int(sum(equal))),
            clarabel.NonnegativeConeT(int(sum(up) + sum(lo))),
        ]
        s = clarabel.DefaultSettings()
        s.verbose = False
        s.tol_gap_abs = s.tol_gap_rel = s.tol_feas = 1e-9
        s.max_iter = 250
        solver = clarabel.DefaultSolver(
            sparse.triu(p.P, format="csc"), p.q, matrix, bound, cones, s
        )
        setup = time.perf_counter()
        r = solver.solve()
        x, z, y = np.asarray(r.x), np.asarray(r.z), np.zeros(len(p.lower))
        e, u = int(sum(equal)), int(sum(up))
        y[equal] = z[:e]
        y[up] += z[e : e + u]
        y[lo] -= z[e + u :]
        status, success, iterations = str(r.status), str(r.status) == "Solved", r.iterations
    else:
        raise ValueError(f"unknown method: {method}")
    end = time.perf_counter()
    return Solution(
        np.asarray([] if x is None else x).copy(),
        np.asarray([] if y is None else y).copy(),
        str(status),
        bool(success),
        int(iterations),
        setup - start,
        end - setup,
        end - start,
    )

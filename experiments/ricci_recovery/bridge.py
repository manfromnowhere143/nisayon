"""One local adapter around the pinned QP boundary. No edits to the controller."""

import inspect
from textwrap import dedent, indent
from time import monotonic_ns
from types import MethodType

import numpy as np
import osqp
from ricci_brain import control
from scipy import sparse

from nisayon.engine.contact_rules import require

from ..ricci_numerics04.numerical_solver import NumericalSetupError, NumericalSolver
from ..ricci_timing.contract import PERIOD
from .problems import continue_setup

# Nanoseconds since release. Include setup in the admission decision. A second
# check separates setup from solve. PIQP cannot be cancelled from Python.
DELIVERY = 1_250_000
QUALIFY = 500_000
ENTER = PERIOD - DELIVERY - QUALIFY - 2_250_000
LAUNCH = PERIOD - DELIVERY - QUALIFY - 1_000_000
FINISH = PERIOD - DELIVERY
POLICIES = "ABCDX"


def bind(controller, engine):
    """Reuse construction and qualification verbatim from the recognized service.

    The contact adapter compiles its cone substitution in a temporary file.
    Check code equality before inserting the single numerical seam. Bind only
    this instance, retaining its original targets and current solution.
    """
    source = dedent(inspect.getsource(control.WholeBodyController.solve))
    source = source.replace("A[0, k + 2] = -0.42", "A[0, k + 2] = -self.cone")
    namespace = vars(control).copy()
    active = inspect.getsource(control).replace("A[0, k + 2] = -0.42", "A[0, k + 2] = -self.cone")
    module = compile(active, "<original-solve>", "exec", dont_inherit=True)
    cls = next(c for c in module.co_consts if getattr(c, "co_name", None) == "WholeBodyController")
    require(controller.solve.__code__ in cls.co_consts, "unexpected active solve")
    body, marker, rest = source.partition("    solver = osqp.OSQP()")
    _, gate, rest = rest.partition("    finite_solution =")
    require(marker and gate, "missing QP boundary")
    commit = "        if ok:\n            self.last_solution = x\n"
    require(rest.count(commit) == 1, "unknown primal commit")
    check = indent(gate + rest.replace(commit, ""), "    ")
    patched = (
        body
        + "    def qualify(result):\n"
        + check
        + "\n    return run(self,P,b,all_constraints,lower,upper,qualify)\n"
    )
    namespace["run"] = engine.run
    exec(compile(patched, "<recovery-solve>", "exec", dont_inherit=True), namespace)
    controller.solve = MethodType(namespace["solve"], controller)


def eligible(meta, valid):
    # A returned, finite solution that missed a physical row tolerance.
    residual = meta.get("max_normalized_constraint_residual")
    return bool(
        valid
        and not meta["ok"]
        and meta["status"] in ("solved", "solved inaccurate")
        and residual is not None
        and np.isfinite(residual)
        and residual > 1
    )


def diagnostic(solver, result, verdict):
    meta = verdict[1]
    info = result.info
    pi = isinstance(solver, NumericalSolver)
    raw = solver.solver.result.info if pi else info
    return dict(
        status=info.status,
        iterations=info.iter,
        qualified=meta["ok"],
        ratio=meta["max_normalized_constraint_residual"],
        polish=None if pi else raw.status_polish,
        primal=raw.primal_res if pi else raw.prim_res,
        dual=raw.dual_res,
        objective=raw.primal_obj if pi else raw.obj_val,
    )


class Engine:
    def __init__(self, policy, clock=monotonic_ns):
        require(policy in tuple(POLICIES), "unknown treatment")
        self.policy = policy
        self.clock = clock

    def begin(self, target, valid, recorded=None):
        self.target = target
        self.valid = valid
        self.recorded = recorded
        self.log = {"marks": {}, "route": "no_qp", "first": None, "second": None}

    def mark(self, name):
        age = self.clock() - self.target if self.recorded is None else self.recorded[name]
        self.log["marks"][name] = age
        return age

    def run(self, controller, P, q, A, lower, upper, check):
        self.mark("built")
        args = dict(
            P=sparse.csc_matrix(P),
            q=q,
            A=sparse.csc_matrix(A),
            l=lower,
            u=upper,
            verbose=False,
            eps_abs=1e-5,
            eps_rel=1e-5,
            max_iter=2000,
            polishing=True,
        )
        self.mark("converted")
        solver = NumericalSolver() if self.policy == "D" else osqp.OSQP()
        try:
            solver.setup(**args)
            if controller.last_solution is not None:
                solver.warm_start(x=controller.last_solution)
        except (osqp.OSQPException, NumericalSetupError) as error:
            self.log["route"] = "setup_failure"
            return np.zeros(29), dict(
                ok=False, status=f"solver_setup_error:{error}", iterations=0, dynamics_residual=None
            )
        self.mark("ready")
        first = solver.solve(raise_error=False)
        self.mark("solved")
        original = check(first)
        self.log["first"] = diagnostic(solver, first, original)
        age = self.mark("checked")
        meta = original[1]
        if meta["ok"]:
            controller.last_solution = first.x
            self.log["route"] = "primary"
            return original
        if not eligible(meta, self.valid):
            self.log["route"] = "ineligible"
            return original
        if self.policy == "A":
            self.log["route"] = "fallback"
            return original
        if age > ENTER:
            self.log["route"] = "expired" if age >= PERIOD else "reserve"
            return original
        try:
            if self.policy == "B":
                continue_setup(solver, q, (PERIOD - DELIVERY - QUALIFY - age) * 1e-9)
                self.mark("prepared")
            else:
                solver = NumericalSolver()
                solver.setup(**args)
                self.mark("prepared")
            if self.mark("launch") > LAUNCH:
                self.log["route"] = "setup_overrun"
                return original
            second = solver.solve(raise_error=False)
            self.mark("returned")
            candidate = check(second)
            self.log["second"] = diagnostic(solver, second, candidate)
        except (osqp.OSQPException, NumericalSetupError, RuntimeError) as error:
            self.log.update(route="rescue_error", error=type(error).__name__)
            self.mark("failed")
            return original
        finish = self.mark("qualified")
        if self.policy == "X":
            self.log["route"] = "shadow"
        elif not candidate[1]["ok"]:
            self.log["route"] = "rejected"
        else:
            # Match the existing commit point, independent of receipt. A late
            # qualified vector remains the next primal even if delivery fails.
            controller.last_solution = second.x
            if finish <= FINISH:
                self.log["route"] = "rescue"
                return candidate
            self.log["route"] = "overrun"
        return original

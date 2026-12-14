"""Execute the pinned G1 world with a local numerical port and delivery clock.

No global replacement, hardware interface or access to the evaluator from
the control policy. Only the outer recorder sees the task signals.
"""

import hashlib
import time
from pathlib import Path
from types import FunctionType, MethodType

import numpy as np
import osqp
import piqp
from ricci_brain.interfaces import Command, valid_packet

from examples.qualification.contact_transition import native
from examples.qualification.contact_transition.refine import _problem
from experiments.ricci_numerics04 import numerical_solver
from nisayon.engine import command_delivery
from nisayon.engine.contact_review import validate_bindings
from nisayon.engine.contact_rules import require
from nisayon.engine.io import file_digest

from . import plan


def bindings():
    source = native.bindings()
    validate_bindings(source)
    require(piqp.__version__ == "0.8.1", "wrong PIQP")
    return {
        "native": source,
        "piqp": piqp.__version__,
        "bridge": file_digest(Path(numerical_solver.__file__)),
        "lock": file_digest(Path(numerical_solver.__file__).parent / "native/uv.lock"),
        "clock": file_digest(Path(command_delivery.__file__)),
        "plan": file_digest(Path(plan.__file__)),
        "capture": file_digest(Path(__file__)),
        "problem": file_digest(Path(_problem.__code__.co_filename)),
    }


def _local(function, **ports):
    # The two source-pinned functions have no closures. Rebind only their
    # dependencies for this instance. Their original module globals survive.
    require(
        not function.__closure__ and ports.keys() <= function.__globals__.keys(), "invalid port"
    )
    fn = FunctionType(
        function.__code__,
        {**function.__globals__, **ports},
        function.__name__,
        function.__defaults__,
    )
    fn.__kwdefaults__ = function.__kwdefaults__
    return fn


def _violation(options, point):
    values = options["A"].toarray() @ point
    excess = np.maximum(0.0, np.maximum(options["l"] - values, values - options["u"]))
    require(len(values) in (104, 110, 116), "unexpected controller layout")
    tolerance = np.full(len(values), 1e-3)
    tolerance[-69:-29] = 0.01
    return float(np.max(excess / tolerance))


class _Conditional:
    def __init__(self, port):
        self.port = port
        self.primary = osqp.OSQP()
        self.warm = None

    def setup(self, **options):
        self.options = options
        self.primary.setup(**options)

    def warm_start(self, *, x):
        self.warm = x
        self.primary.warm_start(x=x)

    def solve(self, *, raise_error):
        original = self.primary.solve(raise_error=raise_error)
        if (
            original.info.status_val not in (1, 2)
            or original.x is None
            or not np.isfinite(original.x).all()
        ):
            return original
        residual = _violation(self.options, original.x)
        if residual <= 1:
            return original
        start = time.perf_counter_ns()
        other = numerical_solver.NumericalSolver()
        other.setup(**self.options)
        if self.warm is not None:
            other.warm_start(x=self.warm)
        revised = other.solve(raise_error=raise_error)
        elapsed = time.perf_counter_ns() - start
        self.port.proof = (self.options, self.warm, original, revised, residual, elapsed)
        return revised


class _Port:
    OSQPException = osqp.OSQPException

    def __init__(self, method, guard):
        self.method = method
        self.guard = guard
        self.proof = None
        self.used = False

    def OSQP(self):
        self.used = True
        if self.method == "dense":
            return numerical_solver.NumericalSolver()
        if self.method == "immediate" or (self.method == "last" and self.guard.repeats == 2):
            return _Conditional(self)
        return osqp.OSQP()

    def record(self):
        if self.proof is None:
            return None
        options, warm, first, second, residual, elapsed = self.proof
        return {
            "problem": _problem(options, warm),
            "first": first.x.tolist(),
            "status": first.info.status,
            "first_violation": residual,
            "second": second.x.tolist(),
            "second_ns": elapsed,
        }


class _TimedPolicy:
    def __init__(self, policy, request):
        self.policy, self.request = policy, request
        self.controller, self.supervisor = policy.controller, policy.supervisor
        self.port = _Port(request["method"], self.supervisor)
        fn = _local(self.controller.solve.__func__, osqp=self.port)
        self.controller.solve = MethodType(fn, self.controller)
        self.clock = command_delivery.CommandClock(plan.PERIOD)
        self.initial = self.supervisor.last.tolist()
        self.limits = self.supervisor.limits.tolist()
        self.events = []

    def step(self, packet, tick, now, *, modeled_elapsed_s):
        guard = self.supervisor
        require(
            modeled_elapsed_s == guard.deadline_s == plan.PERIOD / 1e9, "different prediction edge"
        )
        # Independent actuator side owns the last admitted torque and refusal
        # count. A late worker can retain its estimator and numerical state,
        # but its provisional admission and fixture decision cannot escape.
        before = guard.last.copy(), guard.repeats
        self.port.used, self.port.proof = False, None
        elapsed = duration = proposed = None
        info = {"status": "busy", "ok": False}
        if self.clock.available:
            entry = time.perf_counter_ns()
            command, meta = self.policy.step(packet, tick, now, modeled_elapsed_s=modeled_elapsed_s)
            elapsed = time.perf_counter_ns() - entry
            info = meta["controller"]
            proposed = command.disposition == "accepted"
            mode = self.request["clock"]
            duration = elapsed if mode == "measured" else plan.PERIOD
            stall = self.request["stall"]
            if mode == "injected" and (
                stall == tick or (stall == "retry" and self.port.proof is not None)
            ):
                duration += 1
        state, self.clock = self.clock.advance(tick, duration)
        if state != "ready":
            guard.last, guard.repeats = before
            # Only release-time information is available to this supervisor.
            torque, fallback = guard.admit(guard.last, packet, now, (plan.PERIOD + 1) / 1e9, False)
            command = Command(tick, tuple(torque), False, fallback["mode"])
            meta = {"guard": fallback}
        admitted = command.disposition == "accepted"
        meta["wall_deadline_missed"] = elapsed is not None and elapsed > plan.PERIOD
        velocity = None
        if not admitted and valid_packet(packet, now):
            velocity = list(packet.joint_velocity)
        self.events.append(
            {
                "tick": tick,
                "policy_ns": elapsed,
                "duration_ns": duration,
                "state": state,
                "source": tick if admitted else None,
                "proposed": proposed,
                "sensor": hashlib.sha256(repr(packet).encode()).hexdigest(),
                "task_s": self.policy.task_time if state == "ready" else None,
                "solver": self.port.used,
                "status": info["status"],
                "ok": info["ok"],
                "normalized": info.get("max_normalized_constraint_residual"),
                "retry": self.port.record(),
                "velocity": velocity,
                "torque": list(command.torque_nm),
                "release": command.release_fixture,
            }
        )
        return command, meta


def acquire(request):
    holders = []
    states = []

    def create(reference, recipe):
        timed = _TimedPolicy(native._policy(reference, recipe), request)
        holders.append(timed)
        return timed

    def capture(xs):
        # The original recorder hashes the complete state list before any
        # of its slices. Store a digest of each integration state for prefixes.
        if not states and isinstance(xs, list) and xs and len(xs[0]) != 29:
            states.extend(native._hash(v) for v in xs)
        return native._hash(xs)

    trace = _local(native.acquire, _policy=create, _hash=capture)(request)
    (recorder,) = holders
    require(len(states) == len(recorder.events), "state sequence incomplete")
    return {
        "trace": trace,
        "events": recorder.events,
        "states": states,
        "startup": recorder.initial,
        "limits": recorder.limits,
    }

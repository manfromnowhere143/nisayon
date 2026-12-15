"""Charge the state transition before publishing availability. Drain logs after the run."""

import os
import socket
import sys
from time import monotonic_ns as clock
from time import process_time_ns, thread_time_ns

from examples.qualification.actuator_receipt.receiver import read, send
from nisayon.engine.contact_rules import pin
from nisayon.engine.io import digest

from ..ricci_timing.pace import staged
from ..ricci_timing.worker import Controller
from .protocol import NumericalState


def vector_pin(x):
    return None if x is None else digest(x.tolist())


class Instrument:
    """Observe the existing policy instance without accessing simulated truth."""

    def __init__(self, epoch, arm):
        self.controller = Controller()
        self.solver = self.controller.policy.controller
        self.state = NumericalState(self.solver, epoch, arm)
        step = self.controller.policy.step

        def capture(*args, **kwargs):
            command, self.meta = step(*args, **kwargs)
            return command, self.meta

        self.controller.policy.step = capture

    def compute(self, job):
        self.before = vector_pin(self.solver.last_solution)
        start = clock()
        key = self.state.begin(job)
        self.entry = clock()
        cpu = thread_time_ns()
        command = self.controller.solve(
            job["tick"], job["observation"], job["last"], job["repeats"]
        )
        cpu = thread_time_ns() - cpu
        self.times = {
            "begin": start,
            "snapshot": self.state.snapshot,
            "entry": self.entry,
            "cpu": cpu,
            "returned": clock(),
        }
        self.candidate = vector_pin(self.solver.last_solution)
        return {"key": key, "tick": job["tick"], **command}

    def resolve(self, message, feedback, received):
        checked = self.state.finish(message, feedback, received)
        treated = clock()
        solve = self.meta["controller"]
        self.times.update(receipt=received, checked=checked, treated=treated)
        return {
            "tick": message["tick"],
            "before": self.before,
            "candidate": self.candidate,
            "after": vector_pin(self.solver.last_solution),
            "estimate": digest(self.meta["estimate"]),
            "status": solve["status"],
            "iterations": solve.get("iterations"),
            "residual": solve.get("max_normalized_constraint_residual"),
            "absolute": solve.get("max_constraint_residual"),
            "dynamics": solve.get("dynamics_residual"),
            "reasons": self.meta["guard"]["reasons"],
        }


def serve(stream, arm):
    epoch = pin(read(stream))
    worker = Instrument(epoch, arm)
    send(stream, {"pid": os.getpid(), "epoch": epoch, "initial": worker.controller.initial})
    log = []
    while (job := read(stream)) is not None:
        result = worker.compute(job)
        if job["hold"] == "before":
            staged(job["target"] + 41_000_000)
        message = {
            **result,
            **{k: worker.times[k] for k in ("entry", "returned", "cpu")},
            "sent": clock(),
        }
        send(stream, message)
        feedback = read(stream)
        diagnostic = worker.resolve(message, feedback, clock())
        log.append((diagnostic, worker.times))
        send(stream, {"key": message["key"], "ack": worker.times["checked"], "free": clock()})
    send(stream, {"jobs": len(log), "cpu": process_time_ns()})
    for row in log:
        send(stream, row)
    send(stream, process_time_ns())


if __name__ == "__main__":
    with socket.socket(fileno=int(sys.argv[1])) as link:
        link.settimeout(10)
        with link.makefile("rwb") as stream:
            serve(stream, sys.argv[2])

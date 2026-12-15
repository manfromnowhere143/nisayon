"""Keep N124's exchange. Insert a decision after estimation, before the single solve."""

import socket
import sys
from contextlib import contextmanager
from subprocess import Popen
from time import monotonic_ns
from types import FunctionType

from nisayon.engine.contact_rules import same

from ..ricci_recovery import service
from .actions import Request
from .signals import Sample, Warning


def local(fn, **changes):
    return FunctionType(
        fn.__code__, {**fn.__globals__, **changes}, fn.__name__, fn.__defaults__, fn.__closure__
    )


class Instrument(service.Instrument):
    def __init__(self, epoch, arm, spec, **options):
        super().__init__(epoch, arm, spec, **options)
        policy = self.controller.policy
        self.warning = Warning(spec["rule"])
        self.request = Request(self.solver, spec["action"])
        update = policy.bank.update

        def step(obs, estimate):
            belief = update(obs, estimate)
            start = monotonic_ns()
            sample = Sample(
                obs.acquired_s,
                obs.delivered_s,
                obs.valid,
                obs.gyro,
                obs.foot_wrench[0][2],
                tuple(estimate["qpos"][3:7]),
                policy.task_time,
                estimate["contact_reliable"][0],
                belief["trigger"],
            )
            if self.warning.observe(self.request.tick, sample):
                self.request.issue()
            self.duration += monotonic_ns() - start
            return belief

        policy.bank.update = step

    def compute(self, job):
        tick = job["tick"]
        start = monotonic_ns()
        self.request.begin(tick)
        self.warning.dispatch(tick, job["repeats"])
        self.duration = monotonic_ns() - start
        reply = super().compute(job)
        self.warning.finish(tick, reply["accept"])
        signal = [
            self.warning.miss,
            self.warning.transfer,
            self.warning.fired,
            self.request.effective,
        ]
        self.times.update(warning=signal, warning_ns=self.duration)
        # Numerical replay already requires every QP decision. Bind the
        # warning history independently, including requests without effect.
        return reply


def controlled(spec):
    log = []

    class Fixed(Instrument):
        def compute(self, job):
            reply = super().compute(job)
            log.append((self.times["warning"], self.duration))
            return reply

    rec, score, jobs = local(service.controlled, Instrument=Fixed)(spec)
    return rec, score, jobs, log


def replay(spec, packet):
    expected = {d["tick"]: times["warning"] for d, times, _ in packet["jobs"]}

    class Check(Instrument):
        def compute(self, job):
            reply = super().compute(job)
            same(self.times["warning"], expected[job["tick"]], "different warning")
            return reply

    return local(service.replay, Instrument=Check)(spec, packet)


def process(command, **kwargs):
    same(command[1:3], ["-m", "experiments.ricci_recovery.service"], "unknown worker")
    return Popen([*command[:2], "experiments.ricci_warning.runtime", *command[3:]], **kwargs)


def live(spec):
    connect = contextmanager(local(service.connect.__wrapped__, Popen=process))
    return local(service.live, connect=connect)(spec)


if __name__ == "__main__":
    with socket.socket(fileno=int(sys.argv[1])) as link:
        link.settimeout(10)
        with link.makefile("rwb") as stream:
            local(service.serve, Instrument=Instrument)(stream)

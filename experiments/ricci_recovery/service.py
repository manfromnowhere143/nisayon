"""One pending dispatcher and the existing N122 digest receiver on every arm."""

import os
import socket
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from subprocess import Popen
from time import monotonic_ns as clock
from types import FunctionType, SimpleNamespace

from examples.qualification.actuator_receipt.receiver import read, send
from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import digest

from ..ricci_state import trial, worker
from ..ricci_timing.contract import PERIOD, vector
from ..ricci_timing.dispatch import Calendar
from ..ricci_timing.pace import staged
from .bridge import Engine, bind

DELAY = 22_000_000
PRESSURE = 14_000_000


class Instrument(worker.Instrument):
    def __init__(self, epoch, arm, spec, *, expected=None, fixed=False):
        same(arm, "A", "changed feedback")
        super().__init__(epoch, arm)
        self.engine = Engine(spec["policy"])
        bind(self.solver, self.engine)
        self.spec = spec
        self.fixed = fixed
        self.expected = expected

    def compute(self, job):
        t, target = job["tick"], job["target"]
        obs = job["observation"]
        valid = (
            obs is not None
            and all(obs["valid"][:3])
            and t * 0.02 - obs["acquired_s"] <= 0.040 + 1e-9
        )
        if self.fixed:
            self.engine.clock = lambda: target
        records = None if self.expected is None else self.expected[t]
        self.engine.begin(target, valid, None if records is None else records["marks"])
        live = not self.fixed and self.expected is None
        if live and t in self.spec["pressure"]:
            staged(target + PRESSURE)
        reply = super().compute(job)
        self.times["qp"] = self.engine.log
        if records is not None:
            same(self.engine.log, records, "different numerical path")
        if live and t in self.spec["delay"]:
            staged(target + DELAY)
        return reply


def serve(stream):
    spec = read(stream)
    send(stream, os.getpid())
    for _ in range(5):
        same(read(stream), "sync", "bad probe")
        send(stream, clock())

    # The original worker performs the same single exchange and log drain.
    def factory(epoch, arm):
        same(epoch, digest(spec), "wrong configuration")
        return Instrument(epoch, arm, spec)

    fn = worker.serve
    FunctionType(fn.__code__, {**fn.__globals__, "Instrument": factory})(stream, "A")


@contextmanager
def connect(epoch, spec, packet):
    parent, child = socket.socketpair()
    with parent, child:
        parent.settimeout(10)
        fd = child.fileno()
        command = [sys.executable, "-m", "experiments.ricci_recovery.service", str(fd)]
        with Popen(command, pass_fds=(fd,)) as process:
            child.close()
            try:
                with parent.makefile("rwb") as stream, ThreadPoolExecutor(1) as pool:
                    send(stream, spec)
                    same(read(stream), process.pid, "wrong process")
                    sync = []
                    for _ in range(5):
                        before = clock()
                        send(stream, "sync")
                        sync.append([before, read(stream), clock()])
                    send(stream, epoch)
                    hello = read(stream)
                    same([hello["pid"], hello["epoch"]], [process.pid, epoch], "worker identity")
                    link = trial.Channel(stream, pool, vector(hello["initial"]))
                    link.arm = "A"
                    link.responses = {}
                    dispatcher = Calendar(link, "pending")
                    yield dispatcher
                    for future in dispatcher.futures:
                        future.result(timeout=12)
                    link.finish()
                    for _ in range(link.count):
                        diag, times = read(stream)
                        start, end, feedback = link.responses.pop(diag["tick"])
                        times.update(generating=start, responding=end)
                        packet["jobs"].append([diag, times, feedback])
                    require(not link.responses, "unmatched feedback")
                    packet.update(
                        taken=dispatcher.taken,
                        sync=sync,
                        processes=[os.getpid(), process.pid],
                        worker_total_ns=read(stream),
                    )
                same(process.wait(timeout=5), 0, "worker exit")
            finally:
                if process.poll() is None:
                    process.kill()


def live(spec):
    packet = {"jobs": [], "spans": [], "probes": []}
    run = trial.simulation(spec)
    run.__globals__["connect"] = lambda epoch: connect(epoch, spec, packet)
    record, _ = run(spec, paced=True)
    for event in record["events"]:
        if event["job"] == {}:
            event["job"] = None
    packet["taken"] = [packet["taken"].get(t) for t in range(len(record["events"]))]
    return {"record": record, **packet}


def replay(spec, packet):
    expected = {diag["tick"]: times["qp"] for diag, times, _ in packet["jobs"]}

    def factory(epoch, arm):
        return Instrument(epoch, arm, spec, expected=expected)

    base = trial.controlled
    replay_run = FunctionType(
        base.__code__, {**base.__globals__, "worker": SimpleNamespace(Instrument=factory)}
    )
    return replay_run(spec, packet)


def controlled(spec):
    """Fixed selection times. No recorded sensors, torques or future state."""
    jobs = []

    class Direct(trial.Direct):
        def __init__(self, events):
            self.instrument = Instrument(digest(spec), "A", spec, fixed=True)
            self.initial = self.instrument.controller.initial
            self.worker_cpu = 0

        def start(self, job):
            tick = job["tick"]
            reply = self.instrument.compute(job)
            valid = job["target"] + (DELAY if tick in spec["delay"] else PERIOD)
            message = {**reply, "sent": job["target"]}
            diagnostic = self.instrument.resolve(message, digest(message), valid)
            jobs.append([diagnostic, self.instrument.engine.log])
            return {"reply": reply, "validated": valid}

    run = trial.simulation(spec)
    run.__globals__["Direct"] = Direct
    record, verdict = run(spec)
    return record, verdict, jobs


if __name__ == "__main__":
    with socket.socket(fileno=int(sys.argv[1])) as link:
        link.settimeout(10)
        with link.makefile("rwb") as stream:
            serve(stream)

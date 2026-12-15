"""An instrumented copy of the N122 link. No change to its controller or validator."""

import os
import socket
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from hashlib import sha256
from subprocess import Popen
from threading import get_native_id
from time import monotonic_ns as clock
from time import sleep, thread_time_ns
from types import FunctionType

from examples.qualification.actuator_receipt.receiver import read, send
from nisayon.engine.contact_rules import require, same

from ..ricci_state import trial, worker
from ..ricci_timing.contract import vector
from ..ricci_timing.dispatch import Calendar
from .diagnose import MS

BUFFER = bytes(16_384)


class Recorder:
    def __init__(self, settings):
        self.enabled = settings["trace"]
        self.schedule = dict(settings["schedule"])
        self.probes = []
        self.spans = []

    def inject(self, tick, location):
        mode = self.schedule.get(tick)
        mixed = mode == "mixed" and location in ("wait", "delivery")
        if not mixed and mode != location:
            return
        start = clock()
        cpu = thread_time_ns()
        if location == "cpu":
            while thread_time_ns() - cpu < 24 * MS:
                sha256(BUFFER).digest()
                require(clock() - start < 2_000 * MS, "CPU probe timeout")
        else:
            sleep(0.012 if mixed else 0.024)
        self.probes.append([tick, location, start, clock(), thread_time_ns() - cpu])

    def begin(self):
        if self.enabled:
            return clock(), thread_time_ns(), get_native_id()

    def end(self, role, tick, stamp):
        if stamp is not None:
            start, cpu, thread = stamp
            self.spans.append([role, tick, start, clock(), thread_time_ns() - cpu, thread])


def serve(stream):
    settings = read(stream)
    log = Recorder(settings)
    for _ in range(5):
        same(read(stream), "sync", "missing clock probe")
        send(stream, clock())

    class Instrument(worker.Instrument):
        def __init__(self, *args):
            super().__init__(*args)
            solve = self.controller.solve

            def measured(tick, *inputs):
                stamp = log.begin()
                log.inject(tick, "wait")
                log.inject(tick, "cpu")
                result = solve(tick, *inputs)
                log.end("worker", tick, stamp)
                return result

            self.controller.solve = measured

        def compute(self, job):
            result = super().compute(job)
            log.inject(job["tick"], "delivery")
            return result

    # Only this local function sees the instrument. Drain after the last selection.
    handler = worker.serve
    local = FunctionType(handler.__code__, {**handler.__globals__, "Instrument": Instrument})
    local(stream, "A")
    send(stream, [log.probes, len(log.spans)])
    for span in log.spans:
        send(stream, span)


@contextmanager
def connection(epoch, settings, log, packet):
    class Channel(trial.Channel):
        def _exchange(self, job, slot):
            stamp = log.begin()
            log.inject(job["tick"], "dispatch")
            super()._exchange(job, slot)
            log.end("receiver", job["tick"], stamp)

    parent, child = socket.socketpair()
    with parent, child:
        parent.settimeout(10)
        fd = child.fileno()
        cmd = [sys.executable, "-m", "experiments.ricci_deadline.runtime", str(fd)]
        with Popen(cmd, pass_fds=(fd,)) as process:
            child.close()
            try:
                with parent.makefile("rwb") as stream, ThreadPoolExecutor(1) as pool:
                    send(stream, settings)
                    sync = []
                    for _ in range(5):
                        before = clock()
                        send(stream, "sync")
                        sync.append([before, read(stream), clock()])
                    send(stream, epoch)
                    hello = read(stream)
                    same([hello["pid"], hello["epoch"]], [process.pid, epoch], "worker identity")
                    link = Channel(stream, pool, vector(hello["initial"]))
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
                    require(not link.responses, "unmatched replies")
                    total = read(stream)
                    probes, count = read(stream)
                    same(count, link.count if log.enabled else 0, "worker span loss")
                    log.probes.extend(probes)
                    log.spans.extend(read(stream) for _ in range(count))
                    packet.update(
                        taken=dispatcher.taken,
                        worker_total_ns=total,
                        sync=sync,
                        processes=[os.getpid(), process.pid],
                    )
                same(process.wait(timeout=5), 0, "worker exit")
            finally:
                if process.poll() is None:
                    process.kill()


def live(spec):
    packet = {"jobs": []}
    settings = {k: spec[k] for k in ("trace", "schedule")}
    log = Recorder(settings)
    run = trial.simulation(spec)
    request = run.__globals__["request"]

    def prepare(epoch, tick, *args):
        stamp = log.begin()
        log.inject(tick, "driver")
        job = request(epoch, tick, *args)
        log.end("driver", tick, stamp)
        return job

    run.__globals__.update(
        request=prepare, connect=lambda epoch: connection(epoch, settings, log, packet)
    )
    record, _ = run(spec, paced=True)
    for event in record["events"]:
        if event["job"] == {}:
            event["job"] = None
    packet["taken"] = [packet["taken"].get(t) for t in range(len(record["events"]))]
    packet.update(record=record, probes=sorted(log.probes), spans=log.spans)
    return packet


if __name__ == "__main__":
    with socket.socket(fileno=int(sys.argv[1])) as channel:
        channel.settimeout(10)
        with channel.makefile("rwb") as stream:
            serve(stream)

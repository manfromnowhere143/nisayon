"""The original pending dispatcher and a single worker with an additional obligation."""

import os
import socket
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from subprocess import Popen
from time import monotonic_ns as clock
from time import process_time_ns
from types import FunctionType

from examples.qualification.actuator_receipt.receiver import read, send
from nisayon.engine.contact_rules import integer, require, same

from ..ricci_state import trial, worker
from ..ricci_timing.contract import vector
from ..ricci_timing.dispatch import Calendar
from .archive import FILES, Archive, catalogue


def serve(stream):
    rule, arrival = read(stream)
    start = clock()
    archive = Archive(rule, arrival, tuple(catalogue()))
    require(len(archive.files) == FILES, "incomplete archive")
    send(stream, clock() - start)
    for _ in range(5):
        same(read(stream), "sync", "missing clock probe")
        send(stream, clock())

    class Worker(worker.Instrument):
        def compute(self, job):
            self.release = job["target"]
            return super().compute(job)

        def resolve(self, message, feedback, received):
            result = super().resolve(message, feedback, received)
            # The primary decision and its feedback are already checked. Until
            # this returns, the original worker cannot publish availability.
            archive.advance(message["tick"], self.release)
            return result

    handler = worker.serve
    local = FunctionType(handler.__code__, {**handler.__globals__, "Instrument": Worker})
    local(stream, "A")
    send(stream, len(archive.entries))
    for entry in archive.entries:
        send(stream, entry)
    send(stream, process_time_ns())


@contextmanager
def connect(epoch, spec, packet):
    parent, child = socket.socketpair()
    with parent, child:
        parent.settimeout(10)
        fd = child.fileno()
        command = [sys.executable, "-m", "experiments.ricci_deadline.service", str(fd)]
        with Popen(command, pass_fds=(fd,)) as process:
            child.close()
            try:
                with parent.makefile("rwb") as stream, ThreadPoolExecutor(1) as pool:
                    send(stream, [spec["rule"], spec["arrival"]])
                    packet["preload_ns"] = read(stream)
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
                    total = read(stream)
                    entries = [read(stream) for _ in range(integer(read(stream), 0, FILES))]
                    packet.update(
                        taken=dispatcher.taken,
                        worker_total_ns=total,
                        archive=entries,
                        sync=sync,
                        processes=[os.getpid(), process.pid],
                        drained_cpu_ns=read(stream),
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


if __name__ == "__main__":
    with socket.socket(fileno=int(sys.argv[1])) as channel:
        channel.settimeout(10)
        with channel.makefile("rwb") as stream:
            serve(stream)

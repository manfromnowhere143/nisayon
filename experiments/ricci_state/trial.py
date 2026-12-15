"""Run one live, fixed or replayed history on the pinned Ricci service."""

import os
import socket
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from time import monotonic_ns as clock
from types import FunctionType

from examples.qualification.actuator_receipt.receiver import read, send
from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import digest
from nisayon.qualification.models import fields

from ..ricci_timing.channel import Receiver
from ..ricci_timing.contract import PERIOD, job_key, proposal, request, vector
from ..ricci_timing.dispatch import Calendar
from ..ricci_timing.pace import staged
from ..ricci_timing.run import Direct
from ..ricci_timing.transfer import engine
from . import worker
from .protocol import FEEDBACK, receipt


class Channel(Receiver):
    def _exchange(self, job, slot):
        key = job_key(job)
        sent = clock()
        send(self.stream, job)
        reply = read(self.stream)
        received = clock()
        pin = proposal(reply, key, job["tick"])
        # Publish the immutable validation stamp under the same lock as select().
        with self.lock:
            validated = clock()
            slot.update(sent=sent, reply=reply, received=received, validated=validated)
        generating = clock()
        feedback = pin
        if self.arm in FEEDBACK:
            feedback = receipt(key, pin, validated, job["target"] + PERIOD, reply["accept"])
        responding = clock()
        send(self.stream, feedback)
        done = fields(read(self.stream), {"key", "ack", "free"})
        same(done["key"], key, "wrong availability record")
        require(type(done["ack"]) is int and type(done["free"]) is int, "bad worker receipt")
        with self.lock:
            slot.update(ack=done["ack"], free=done["free"], ready=clock())
        self.responses[job["tick"]] = (generating, responding, feedback)


@contextmanager
def connection(epoch, arm, ledger):
    parent, child = socket.socketpair()
    with parent, child:
        parent.settimeout(10)
        fd = child.fileno()
        cmd = [sys.executable, "-m", worker.__name__, str(fd), arm]
        with subprocess.Popen(cmd, pass_fds=(fd,)) as proc:
            child.close()
            try:
                with parent.makefile("rwb") as stream, ThreadPoolExecutor(max_workers=1) as pool:
                    send(stream, epoch)
                    hello = fields(read(stream), {"pid", "epoch", "initial"})
                    same([hello["pid"], hello["epoch"]], [proc.pid, epoch], "wrong worker")
                    require(proc.pid != os.getpid(), "worker process missing")
                    link = Channel(stream, pool, vector(hello["initial"]))
                    link.arm = arm
                    link.responses = {}
                    dispatch = Calendar(link, "pending")
                    yield dispatch
                    for future in dispatch.futures:
                        future.result(timeout=12)
                    link.finish()
                    ledger["taken"] = dispatch.taken
                    for _ in range(link.count):
                        diag, times = read(stream)
                        start, end, feedback = link.responses.pop(diag["tick"])
                        times.update(generating=start, responding=end)
                        ledger["jobs"].append([diag, times, feedback])
                    require(not link.responses, "missing worker log")
                    ledger["worker_total_ns"] = read(stream)
                require(proc.wait(timeout=5) == 0, "worker exit")
            finally:
                if proc.poll() is None:
                    proc.kill()


def simulation(spec):
    run = engine(spec["condition"]["seed"], staged)
    base = run.__globals__["Plant"]
    recipe = spec["recipe"]

    class Contact(base):
        def __init__(self, initial):
            super().__init__(initial)
            mu = recipe["mu_milli"] / 1000
            if mu != self.soles[0]:
                for side in ("left", "right"):
                    for i in range(4):
                        self.m.geom(f"{side}_sole_{i}").friction[0] = mu
                self.soles = [
                    float(self.m.geom(f"{s}_sole_{i}").friction[0])
                    for s in ("left", "right")
                    for i in range(4)
                ]
                self.truth = [self.measure()]

        # The original trace checks the installed friction against its local recipe.
        trace = FunctionType(base.trace.__code__, {**base.trace.__globals__, "ROOT": recipe})

    def submit(*args):
        job = request(*args)
        job["hold"] = "before" if job["tick"] in spec["holds"] else "none"
        return job

    run.__globals__.update(Plant=Contact, request=submit)
    return run


def live(spec):
    ledger = {"jobs": []}
    run = simulation(spec)
    run.__globals__["connect"] = lambda epoch: connection(epoch, spec["arm"], ledger)
    record, _ = run(spec, paced=True)
    for row in record["events"]:
        if row["job"] == {}:
            row["job"] = None
    ledger["taken"] = [ledger["taken"].get(t) for t in range(len(record["events"]))]
    return {"record": record, **ledger}


def controlled(spec, packet=None):
    """Drive the same computation under a prescribed or verified measured calendar."""
    arm = spec["arm"]
    jobs = []
    replay = None if packet is None else packet["record"]

    class Fixed(Direct):
        def __init__(self, events):
            self.instrument = worker.Instrument(digest(spec), arm)
            self.initial = self.instrument.controller.initial
            self.worker_cpu = 0
            self.events = events

        def start(self, job):
            tick, target = job["tick"], job["target"]
            if self.events is None:
                if tick - 1 in spec["holds"]:
                    return None
            elif self.events[tick]["job"] is None:
                return None
            reply = self.instrument.compute(job)
            if self.events is None:
                # Logical times for development only. No elapsed-time inference.
                validated = target + (41_000_000 if tick in spec["holds"] else PERIOD)
                message = {**reply, "sent": target}
                feedback = digest(message)
                if arm in FEEDBACK:
                    feedback = receipt(
                        reply["key"], feedback, validated, target + PERIOD, reply["accept"]
                    )
                slot = {"reply": reply, "validated": validated}
                received = validated
            else:
                slot = self.events[tick]["job"]
                message = slot["reply"]
                same(reply, {k: message[k] for k in reply}, "changed solver input or output")
                _, times, feedback = packet["jobs"][len(jobs)]
                received = times["receipt"]
            jobs.append(self.instrument.resolve(message, feedback, received))
            return slot

    run = simulation(spec)
    run.__globals__["Direct"] = Fixed
    record, verdict = run(spec, replay=replay)
    if packet is not None:
        same(jobs, [row[0] for row in packet["jobs"]], "changed diagnostics or state")
    return record, verdict, jobs

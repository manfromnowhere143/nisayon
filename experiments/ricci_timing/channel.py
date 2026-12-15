"""One local connection, at most one outstanding job. No public listener."""

import os
import socket
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Lock
from time import monotonic_ns as clock

from examples.qualification.actuator_receipt.receiver import read, send
from nisayon.engine.contact_rules import require, same
from nisayon.qualification.models import fields

from . import worker
from .contract import PERIOD, job_key, proposal, vector


class Receiver:
    """Publish validation before replying. Report availability only after the worker checks it."""

    def __init__(self, stream, executor, initial):
        self.initial = initial
        self.stream = stream
        self.executor = executor
        self.lock = Lock()
        self.previous = None
        self.future = None
        self.count = 0

    def _exchange(self, job, slot):
        key = job_key(job)
        sent = clock()
        send(self.stream, job)
        reply = read(self.stream)
        received = clock()
        pin = proposal(reply, key, job["tick"])
        with self.lock:
            slot.update(sent=sent, reply=reply, received=received, validated=clock())
        send(self.stream, pin)
        done = read(self.stream)
        fields(done, {"key", "ack", "free"})
        same(done["key"], key, "wrong availability record")
        require(type(done["ack"]) is int and type(done["free"]) is int, "bad worker receipt")
        with self.lock:
            slot.update(ack=done["ack"], free=done["free"], ready=clock())

    def start(self, job):
        if self.future is not None and self.future.done():
            self.future.result()
        with self.lock:
            if self.previous is not None:
                ready = self.previous.get("ready")
                if ready is None or ready > job["target"]:
                    return None
            slot = {}
            self.previous = slot
            self.count += 1
        self.future = self.executor.submit(self._exchange, job, slot)
        return slot

    def select(self, slot, target):
        with self.lock:
            if slot and slot.get("validated", target + PERIOD + 1) <= target + PERIOD:
                return slot["reply"]
            return None

    def finish(self):
        if self.future:
            self.future.result(timeout=12)
        send(self.stream, None)
        result = read(self.stream)
        same(result["jobs"], self.count, "worker job count")
        self.worker_cpu = result["cpu"]


@contextmanager
def connect(epoch):
    parent, child = socket.socketpair()
    with parent, child:
        parent.settimeout(10)
        process = subprocess.Popen(
            [sys.executable, "-m", worker.__name__, str(child.fileno())],
            pass_fds=(child.fileno(),),
        )
        child.close()
        try:
            with parent.makefile("rwb") as stream, ThreadPoolExecutor(max_workers=1) as executor:
                send(stream, epoch)
                hello = read(stream)
                fields(hello, {"pid", "epoch", "initial"})
                same([hello["pid"], hello["epoch"]], [process.pid, epoch], "worker identity")
                require(process.pid != os.getpid(), "worker process missing")
                receiver = Receiver(stream, executor, vector(hello["initial"]))
                yield receiver
                receiver.finish()
            require(process.wait(timeout=5) == 0, "worker failed")
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()

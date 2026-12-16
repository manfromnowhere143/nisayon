"""Bounded timing probes. One thread owns each lane. No log IO during motion."""

import ctypes
import os
import threading
from time import get_clock_info, monotonic_ns, thread_time_ns

from nisayon.engine.contact_rules import require

CAPACITY = 800 * 38
LANES = ("loop", "backup", "worker")
NS = 10**9


class Clocks:
    def __init__(self):
        class Scale(ctypes.Structure):
            _fields_ = [("num", ctypes.c_uint32), ("den", ctypes.c_uint32)]

        lib = ctypes.PyDLL(None)
        scale = Scale()
        require(get_clock_info("monotonic").implementation == "mach_absolute_time()", "Mach epoch")
        require(
            lib.mach_timebase_info(ctypes.byref(scale)) == 0 and scale.den and scale.num, "timebase"
        )
        self.ratio = (scale.num, scale.den)
        self.raw = lib.mach_continuous_time
        self.raw.argtypes = []
        self.raw.restype = ctypes.c_uint64

    def read(self):
        lo = monotonic_ns()
        continuous = self.raw()
        cpu = thread_time_ns()
        hi = monotonic_ns()
        return lo, hi, cpu, continuous

    def identity(self):
        return dict(
            pid=os.getpid(), thread=threading.get_native_id(), ratio=self.ratio, stamp=self.read()
        )


class Buffer:
    def __init__(self, clock, limit=CAPACITY):
        self.clock = clock
        self.cursor = 0
        self.dropped = 0
        self.records = [None] * limit
        self.thread = None

    def mark(self, j, event, arg=0):
        stamp = self.clock.read()
        if self.thread is None:
            self.thread = threading.get_native_id()
        if self.cursor >= len(self.records):
            self.dropped += 1
            return
        self.records[self.cursor] = (j, event, arg, *stamp)
        self.cursor += 1

    def export(self):
        return dict(
            pid=os.getpid(),
            thread=self.thread,
            dropped=self.dropped,
            limit=len(self.records),
            events=self.records[: self.cursor],
        )


def child():
    # One small identity record at process start, before the worker or driver is ready.
    import json
    import runpy
    import sys

    fd = int(sys.argv[1])
    module = sys.argv[2]
    sys.argv = sys.argv[2:]
    os.write(fd, json.dumps(Clocks().identity()).encode())
    os.close(fd)
    runpy.run_module(module, run_name="__main__", alter_sys=True)


if __name__ == "__main__":
    child()

"""Child-process entry points. No exported socket, priority change or busy wait for a timer."""

import hashlib
import json
import select
import socket
import sys
from time import monotonic_ns as now
from time import process_time_ns
from types import FunctionType

from nisayon.engine.contact_rules import require

from ..ricci_timing.pace import staged
from .protocol import CONDITIONS, LOAD_FILE, LOAD_SHA


def load():
    """One bounded stream of real archive checks. EOF also stops an orphaned child."""
    data = LOAD_FILE.read_bytes()
    require(hashlib.sha256(data).hexdigest() == LOAD_SHA, "load file changed")
    count = 0
    start = now()
    cpu = process_time_ns()
    print("ready", flush=True)
    while not select.select([sys.stdin], [], [], 0)[0]:
        require(hashlib.sha256(data).hexdigest() == LOAD_SHA, "in-memory record changed")
        count += 1
        if count % 256 == 0:
            require(now() - start < 60_000_000_000, "load watchdog")
    print(
        json.dumps(
            {
                "start": start,
                "end": now(),
                "cpu": process_time_ns() - cpu,
                "count": count,
                "file": LOAD_SHA,
            }
        )
    )


def serve(fd, condition):
    from ..ricci_timing import worker

    _, floor_ms, timer = CONDITIONS[condition]
    handler = worker.serve
    if timer == "staged":
        # Rebind exactly two dependencies on a private function. No edits to N120 or
        # the global worker namespace. The policy and wire code are byte-identical.
        require(
            not handler.__closure__ and {"wait_until", "WAIT"} <= set(handler.__code__.co_names),
            "unexpected worker",
        )
        handler = FunctionType(
            handler.__code__,
            {**handler.__globals__, "wait_until": staged, "WAIT": floor_ms * 1_000_000},
        )
    with socket.socket(fileno=fd) as link:
        link.settimeout(10)
        with link.makefile("rwb") as stream:
            handler(stream)


if __name__ == "__main__":
    if sys.argv[1:] == ["load"]:
        load()
    else:
        serve(int(sys.argv[1]), sys.argv[2])

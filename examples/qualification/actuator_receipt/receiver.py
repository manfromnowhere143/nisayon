"""Second process. No simulator, solver, policy, task score or network listener."""

import math
import os
import select
import socket
import sys
from time import monotonic_ns, process_time_ns

from examples.qualification.command_delivery.audit import LIMITS
from nisayon.engine.contact_rules import pin, require, same
from nisayon.engine.io import canonical_bytes, decode_json, digest
from nisayon.qualification.models import fields

from .plan import HOLD_NS


def send(stream, data):
    line = canonical_bytes(data)
    require(len(line) < 8192, "oversized message")
    stream.write(line + b"\n")
    stream.flush()


def read(stream):
    line = stream.readline(8193)
    require(line.endswith(b"\n") and len(line) <= 8192, "missing or truncated message")
    return decode_json(line)


def _hold(start):
    # An experimental transport stall, present on exactly one designated job.
    while (ns := start + HOLD_NS - monotonic_ns()) > 0:
        select.select([], [], [], ns / 1e9)


def check(proposal, header):
    fields(proposal, {"header", "torque", "release", "accepted"})
    same(proposal["header"], digest(header), "changed input")
    require(type(proposal["accepted"]) is bool and type(proposal["release"]) is bool, "bad flags")
    require(not proposal["release"] or proposal["accepted"], "fixture on a refusal")
    require(
        all(
            type(v) in (float, int) and math.isfinite(v) and abs(v) <= limit
            for v, limit in zip(proposal["torque"], LIMITS, strict=True)
        ),
        "invalid torque",
    )
    return digest(proposal)


def serve(stream):
    setup = read(stream)
    epoch = pin(setup["epoch"])
    send(stream, {"epoch": epoch, "pid": os.getpid()})
    tick = 0
    while (header := read(stream)) is not None:
        fields(header, {"epoch", "tick", "sensor", "start", "last", "velocity", "sample", "active"})
        same([header["epoch"], header["tick"]], [epoch, tick], "wrong release")
        pin(header["sensor"])
        same(
            header["sample"],
            None if not tick else [tick * 10 - 2, tick * 20_000_000 - 4_000_000, tick * 20_000_000],
            "stale observation",
        )
        dq = header["velocity"]
        backup = [
            min(limit, max(-limit, u - 1.5 * v))
            for limit, u, v in zip(LIMITS, header["last"], dq, strict=True)
        ]
        prepared = monotonic_ns()
        key = stamp = None
        if header["active"]:
            proposal = read(stream)
            if tick == setup["target"] and setup["delay"] == "before":
                _hold(header["start"])
            key = check(proposal, header)
            stamp = monotonic_ns()
            if tick == setup["target"] and setup["delay"] == "after":
                _hold(header["start"])
        send(
            stream,
            {
                "epoch": epoch,
                "tick": tick,
                "command": key,
                "backup": backup,
                "prepared": prepared,
                "validated": stamp,
                "respond": monotonic_ns(),
            },
        )
        tick += 1
    send(stream, {"count": tick, "cpu_ns": process_time_ns()})


if __name__ == "__main__":
    with socket.socket(fileno=int(sys.argv[1])) as link:
        link.settimeout(15)
        with link.makefile("rwb") as stream:
            serve(stream)

"""Read samples on a private socket. This process has no simulator or numerical solver."""

import os
import select
import socket
import sys
from time import monotonic_ns as clock
from time import process_time_ns

from examples.qualification.actuator_receipt.receiver import read, send
from nisayon.engine.contact_rules import require, same

from ..ricci_timing.contract import job_key, request
from .port import encoder, prepare


def job(packet):
    result = request(
        packet["epoch"],
        packet["tick"],
        packet["target"],
        "ordinary",
        packet["last"],
        packet["repeats"],
        packet["observation"],
    )
    result["hold"] = "none"
    return result


def serve(stream):
    arm, delayed, duration = read(stream)
    require(arm in ("inline", "relay", "direct"), "driver role")
    send(stream, os.getpid())
    count = 0
    while True:
        header = read(stream)
        if header is None:
            send(stream, [count, process_time_ns()])
            return
        tick, target = header
        same(tick, count, "release order")
        before = clock()
        if tick == delayed:
            while (ns := target + duration - clock()) > 0:
                select.select([], [], [], ns * 1e-9)
        reading = clock()
        packet = read(stream)
        received = clock()
        same([packet["tick"], packet["target"]], header, "wrong driver packet")
        started = process_time_ns()
        obs = packet["observation"]
        velocity = encoder(obs, tick)
        result = job(packet)
        key = job_key(result)
        begin = clock()
        torque = prepare(packet["last"], velocity) if arm == "inline" else None
        computed = clock()
        send(
            stream,
            dict(
                job=result,
                key=key,
                backup=torque,
                marks=[before, reading, received, begin, computed, clock()],
                cpu=process_time_ns() - started,
            ),
        )
        count += 1


if __name__ == "__main__":
    with socket.socket(fileno=int(sys.argv[1])) as link:
        link.settimeout(15)
        with link.makefile("rwb") as stream:
            serve(stream)

"""Measure a missing proposal while the existing G1 supervisor continues."""

import argparse
import hashlib
import os
import secrets
import select
import socket
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from time import monotonic_ns as clock
from time import thread_time_ns

from examples.qualification.command_delivery import native
from examples.qualification.command_delivery.audit import LIMITS
from nisayon.engine.contact_rules import require, same
from nisayon.engine.declarations import _write_once
from nisayon.engine.io import digest, file_digest

from . import availability, receiver, schedule_review, workload
from .availability import FIRST
from .plan import PERIOD
from .receiver import read, send


def _at(target):
    while (left := target - clock()) > 0:
        select.select([], [], [], left / 1e9)


@contextmanager
def _peer(epoch, costs):
    parent, child = socket.socketpair()
    with parent, child:
        parent.settimeout(10)
        proc = subprocess.Popen(
            [sys.executable, "-m", receiver.__name__, str(child.fileno())],
            pass_fds=(child.fileno(),),
        )
        try:
            child.close()
            with parent.makefile("rwb") as stream:
                send(stream, {"epoch": epoch, "delay": "none", "target": None})
                same(read(stream), {"pid": proc.pid, "epoch": epoch}, "different peer")
                yield stream
                send(stream, None)
                costs[epoch] = {"pid": proc.pid, **read(stream)}
            require(proc.wait(timeout=5) == 0, "abnormal peer exit")
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


class _Profile:
    def __init__(self, policy, spans):
        self.inner, self.spans = policy, spans

    @property
    def task_time(self):
        return self.inner.task_time

    def step(self, packet, tick, *args, **kwargs):
        begin, cpu = clock(), thread_time_ns()
        result = self.inner.step(packet, tick, *args, **kwargs)
        used, end = thread_time_ns(), clock()
        self.spans.append([tick, begin, cpu, used, end])
        self.proposed = result[0]
        return result


def _collect(stream, slot):
    slot["receipt"] = read(stream)
    slot["seen"] = clock()


def execute(request, trace):
    begin = clock()
    peers, spans, rows = {}, [], []
    epochs = [digest([request, name]) for name in ("serial", "separate")]

    class Probe(native._TimedPolicy):
        def __init__(self, policy, spec):
            super().__init__(policy, spec)
            self.policy = _Profile(policy, spans)
            self.clock = workload._Schedule(trace, "receiver")

        def step(self, packet, tick, now, *, modeled_elapsed_s):
            if tick == FIRST:
                self.origin = clock()
            elif tick > FIRST:
                _at(self.origin + (tick - FIRST) * PERIOD)
            released = clock() if tick != FIRST else self.origin
            last = self.supervisor.last.tolist()
            velocity = [0.0] * 29 if packet is None else list(packet.joint_velocity)
            inline = [
                max(-bound, min(bound, u - 1.5 * v))
                for u, v, bound in zip(last, velocity, LIMITS, strict=True)
            ]
            inline_end = clock()
            common = {
                "tick": tick,
                "start": released,
                "last": last,
                "velocity": velocity,
                "sensor": hashlib.sha256(repr(packet).encode()).hexdigest(),
                "sample": None
                if packet is None
                else [packet.tick, round(packet.acquired_s * 1e9), round(packet.delivered_s * 1e9)],
            }
            active = tick in (FIRST - 1, FIRST)
            one = {"header": {**common, "epoch": epochs[0], "active": active}}
            two = {"header": {**common, "epoch": epochs[1], "active": False}}
            if tick <= FIRST:
                one["sent"] = clock()
                send(serial, one["header"])
            two["sent"] = clock()
            send(separate, two["header"])
            _collect(separate, two)
            result = super().step(packet, tick, now, modeled_elapsed_s=modeled_elapsed_s)
            self.events[-1]["duration_ns"] = self.clock.service
            if active:
                proposed = self.policy.proposed
                one["proposal"] = {
                    "header": digest(one["header"]),
                    "torque": list(proposed.torque_nm),
                    "accepted": proposed.disposition == "accepted",
                    "release": proposed.release_fixture,
                }
            if tick < FIRST:
                if active:
                    one["submitted"] = clock()
                    send(serial, one["proposal"])
                _collect(serial, one)
            if tick >= FIRST - 1:
                rows.append({"inline": inline, "ready": inline_end, "serial": one, "separate": two})
            if tick == FIRST + 2:
                # Drain after all three inputs, retaining their absolute edges.
                blocked = rows[1]["serial"]
                _at(blocked["header"]["start"] + trace[FIRST][1])
                blocked["submitted"] = clock()
                send(serial, blocked["proposal"])
                _collect(serial, blocked)
                for row in rows[2:]:
                    slot = row["serial"]
                    slot["sent"] = clock()
                    send(serial, slot["header"])
                    _collect(serial, slot)
            return result

    with _peer(epochs[0], peers) as serial, _peer(epochs[1], peers) as separate:
        setup = clock() - begin
        trial = native._local(native.acquire, _TimedPolicy=Probe)(request)
    return {
        "trial": trial,
        "spans": spans,
        "rows": rows,
        "peers": peers,
        "sender": os.getpid(),
        "begin": begin,
        "setup_ns": setup,
        "end": clock(),
    }


def bindings():
    return {
        **native.bindings(),
        "driver": file_digest(Path(__file__)),
        "route": file_digest(Path(receiver.__file__)),
        "schedule": file_digest(Path(workload.__file__)),
        "timing_plan": file_digest(Path(schedule_review.__file__)),
        "design": file_digest(Path(availability.__file__)),
    }


def run(folder):
    start = clock()
    spec, frame = availability.design(bindings(), secrets.token_hex(32))
    request = {"plan": digest(spec), "index": 0, **spec["assignments"][0]}
    folder.mkdir(parents=True, exist_ok=False)
    _write_once(folder / "plan.json", spec)
    _write_once(folder / "00.start.json", request)
    try:
        result = execute(request, frame[2])
        same(bindings(), spec["bindings"], "changed source")
        _write_once(folder / "00.result.json", result)
    except Exception as exc:
        _write_once(
            folder / "00.failed.json",
            {
                "elapsed_ns": clock() - start,
                "request": digest(request),
                "error": type(exc).__name__,
            },
        )
        raise
    _write_once(folder / "cost.json", {"elapsed_ns": clock() - start})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    run(parser.parse_args().directory)

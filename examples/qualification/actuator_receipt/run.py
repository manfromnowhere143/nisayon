"""Acquire measured round trips and re-integrate the G1 world at each edge."""

import argparse
import hashlib
import os
import secrets
import socket
import subprocess
import sys
from pathlib import Path
from time import monotonic_ns as clock

from examples.qualification.command_delivery import native
from nisayon.engine.command_delivery import CommandClock
from nisayon.engine.contact_rules import assess, require, same
from nisayon.engine.declarations import _write_once
from nisayon.engine.io import digest, file_digest

from . import plan, receiver
from .plan import PERIOD
from .receiver import read, send


class Route:
    def __init__(self, stream, epoch, request, policy):
        self.stream, self.epoch, self.spec, self.inner = stream, epoch, request, policy
        self.worker = CommandClock(PERIOD)
        self.records = []

    @property
    def task_time(self):
        return self.inner.task_time

    @property
    def available(self):
        return self.worker.available

    def begin(self, packet, tick, last):
        start = clock()
        self.header = {
            "start": start,
            "epoch": self.epoch,
            "tick": tick,
            "sensor": hashlib.sha256(repr(packet).encode()).hexdigest(),
            "sample": None
            if packet is None
            else [packet.tick, round(packet.acquired_s * 1e9), round(packet.delivered_s * 1e9)],
            "last": last.tolist(),
            "velocity": [0.0] * 29 if packet is None else list(packet.joint_velocity),
            "active": self.available,
        }
        send(self.stream, self.header)
        self.job = None

    def step(self, packet, tick, now, *, modeled_elapsed_s):
        entry = clock()
        command, meta = self.inner.step(packet, tick, now, modeled_elapsed_s=modeled_elapsed_s)
        returned = clock()
        proposal = {
            "header": digest(self.header),
            "torque": list(command.torque_nm),
            "accepted": command.disposition == "accepted",
            "release": command.release_fixture,
        }
        key = digest(proposal)
        sent = clock()
        send(self.stream, proposal)
        self.job = {
            "entry": entry,
            "return": returned,
            "sent": sent,
            "proposal": proposal,
            "key": key,
        }
        return command, meta

    def advance(self, tick, elapsed):
        ack = read(self.stream)
        key = self.job["key"] if self.job else None
        same([ack["epoch"], ack["tick"], ack["command"]], [self.epoch, tick, key], "wrong reply")
        reply = clock()
        self.records.append({"ingress": self.header, "job": self.job, "ack": ack, "reply": reply})
        duration = None
        if self.available:
            require(elapsed is not None and self.job is not None, "missing active job")
            measured = self.spec["target"] in (None, tick)
            origin = self.header["start"]
            duration = reply - origin if measured else PERIOD
            edge = reply if self.spec["gate"] == "reply" else ack["validated"]
            ready = not measured or edge - origin <= PERIOD
        state, self.worker = self.worker.advance(tick, duration)
        if state != "busy" and ready:
            state = "ready"
        self.duration = duration
        return state, self


def execute(request):
    epoch = digest(request)
    start = clock()
    parent, child = socket.socketpair()
    with parent, child:
        parent.settimeout(15)
        process = subprocess.Popen(
            [sys.executable, "-m", receiver.__name__, str(child.fileno())],
            pass_fds=(child.fileno(),),
        )
        child.close()
        try:
            with parent.makefile("rwb") as stream:
                send(
                    stream, {"epoch": epoch, "delay": request["delay"], "target": request["target"]}
                )
                same(read(stream), {"epoch": epoch, "pid": process.pid}, "unknown peer")
                setup = clock() - start
                rows = []

                class Measured(native._TimedPolicy):
                    def __init__(self, policy, spec):
                        super().__init__(policy, spec)
                        self.clock = self.policy = Route(stream, epoch, spec, policy)

                    def step(self, packet, tick, now, *, modeled_elapsed_s):
                        self.clock.begin(packet, tick, self.supervisor.last)
                        command, meta = super().step(
                            packet, tick, now, modeled_elapsed_s=modeled_elapsed_s
                        )
                        observation = self.clock.records[-1]
                        rows.append(observation)
                        event = self.events[-1]
                        if event["source"] is None:
                            same(
                                observation["ack"]["backup"],
                                event["torque"],
                                "different local fallback",
                            )
                        event["duration_ns"] = self.clock.duration
                        job = observation["job"]
                        if job:
                            elapsed = job["return"] - job["entry"]
                            event["policy_ns"] = elapsed
                            meta["wall_deadline_missed"] = elapsed > PERIOD
                        return command, meta

                trial = native._local(native.acquire, _TimedPolicy=Measured)(request)
                send(stream, None)
                final = read(stream)
                same(final["count"], len(rows), "lost jobs")
            require(process.wait(timeout=5) == 0, "peer failed")
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
    return {
        "trial": trial,
        "rows": rows,
        "cost": {
            "setup_ns": setup,
            "wall_ns": clock() - start,
            "receiver_cpu_ns": final["cpu_ns"],
            "sender": os.getpid(),
            "receiver": process.pid,
        },
    }


def sources():
    return {
        **native.bindings(),
        "driver": file_digest(Path(__file__)),
        "route": file_digest(Path(receiver.__file__)),
        "assignment": file_digest(Path(plan.__file__)),
    }


def run(phase, folder):
    start = clock()
    spec = plan.plan(phase, sources(), secrets.token_hex(32))
    folder.mkdir(parents=True, exist_ok=False)
    _write_once(folder / "plan.json", spec)
    for i, slot in enumerate(spec["assignments"]):
        request = {"plan": digest(spec), "index": i, **slot}
        _write_once(folder / f"{i:02}.start.json", request)
        try:
            result = execute(request)
            task = assess(result["trial"]["trace"], request)
            same(sources(), spec["bindings"], "changed source")
            _write_once(folder / f"{i:02}.result.json", result)
        except Exception as error:
            _write_once(
                folder / f"{i:02}.failed.json",
                {
                    "elapsed_ns": clock() - start,
                    "request": digest(request),
                    "error": type(error).__name__,
                },
            )
            raise
        print(i, task["outcome"], task["ticks"], flush=True)
    _write_once(folder / "cost.json", {"elapsed_ns": clock() - start})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["natural", "stall", "smoke"])
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    run(args.phase, args.directory)

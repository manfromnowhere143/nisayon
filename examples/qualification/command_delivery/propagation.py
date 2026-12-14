"""Expose one inertial prediction without changing the historical G1 estimator."""

import argparse
import time
from dataclasses import replace
from pathlib import Path

from nisayon.engine import pending_delivery
from nisayon.engine.contact_rules import assess, require, same
from nisayon.engine.io import digest, file_digest

from . import carry, handover, landing, observation
from .plan import PERIOD, PROTOCOL

ARMS = ("stamp", "held", "current", "full")
reference = landing.reference


def manifest(bindings, cases):
    return {
        "phase": "propagation",
        "contract": digest(PROTOCOL),
        "bindings": bindings,
        "nominal": landing.PRIOR,
        "assignments": [
            pair["slot"] | {"schedule": "skip", "operation": op}
            for i, pair in enumerate(cases.values())
            for op in ARMS[i:] + ARMS[:i]
        ],
    }


class _Predicted(Exception):
    """Stop at the first kinematic operation after the original IMU prediction."""


def _stop(packet):
    raise _Predicted


def _update(estimator, packet, previous, operation):
    if operation == "stamp":
        return
    if operation == "full":
        require(estimator.update(packet), "failed full update")
        return
    require(operation in ("held", "current"), "unknown prediction")
    if operation == "held":
        packet = replace(packet, gyro=previous.gyro, specific_force=previous.specific_force)
    # This instance alone exits before contact kinematics, hysteresis and
    # corrections. Restore class lookup even when the native update fails.
    require("_kinematics" not in vars(estimator), "unexpected estimator override")
    estimator._kinematics = _stop
    try:
        estimator.update(packet)
    except _Predicted:
        return
    finally:
        del estimator._kinematics
    raise ValueError("prediction boundary not reached")


def _packet(packet):
    return {
        "raw": repr(packet),
        "gyro": list(packet.gyro),
        "specific_force": list(packet.specific_force),
    }


def _snapshot(worker):
    f = worker.policy.filter
    return {
        "last_packet": worker.policy.last_tick,
        "filter_s": f.last,
        "warm": worker.controller.last_solution.tolist(),
        "accepted": worker.supervisor.last.tolist(),
        "refusals": worker.supervisor.repeats,
        "p": f.p.tolist(),
        "v": f.v.tolist(),
        "R": f.R.tolist(),
        "bg": f.bg.tolist(),
        "ba": f.ba.tolist(),
        "covariance": digest(f.P.tolist()),
        "contact": digest([f.contacts.tolist(), f.reliable, f.rejected, f.innovations]),
        "reliable": list(f.reliable),
    }


def _execute(request):
    from . import native

    k = request["late"]
    proof = {}

    class Probe(native._TimedPolicy):
        def __init__(self, policy, spec):
            super().__init__(policy, spec)
            self.clock = handover._Schedule(spec)

        def step(self, packet, tick, now, *, modeled_elapsed_s):
            age = None if packet is None else round((now - packet.acquired_s) * 1e9) + PERIOD
            command, meta = super().step(packet, tick, now, modeled_elapsed_s=modeled_elapsed_s)
            event = self.events[-1]
            event.update(
                duration_ns=self.clock.service, budget_ns=self.clock.budget, age_at_edge_ns=age
            )
            if tick == k:
                self.previous = packet
            if tick == k + 1:
                require(event["state"] == "busy" and not event["solver"], "expected skipped job")
                proof["previous"] = _packet(self.previous)
                proof["current"] = _packet(packet)
                proof["before"] = _snapshot(self)
                start = time.perf_counter_ns()
                require(
                    native.valid_packet(packet, now) and packet.tick > self.policy.last_tick,
                    "invalid sample",
                )
                self.policy.last_tick = packet.tick
                _update(self.policy.filter, packet, self.previous, request["operation"])
                proof["update_ns"] = time.perf_counter_ns() - start
                proof["after"] = _snapshot(self)
            return command, meta

    trial = native._local(native.acquire, _TimedPolicy=Probe)(request)
    require(proof, "missing intermediate packet")
    return {**trial, "propagation": proof}


def run(folder):
    from nisayon.engine.declarations import _write_once

    from . import native

    def bindings():
        modules = (handover, carry, observation, landing)
        return {
            **native.bindings(),
            "driver": file_digest(Path(__file__)),
            "pending": file_digest(Path(pending_delivery.__file__)),
            **{m.__name__.split(".")[-1]: file_digest(Path(m.__file__)) for m in modules},
        }

    started = time.perf_counter_ns()
    spec = manifest(bindings(), reference(handover.FOLDER))
    folder.mkdir(parents=True, exist_ok=False)
    _write_once(folder / "plan.json", spec)
    for i, slot in enumerate(spec["assignments"]):
        request = {"plan": digest(spec), "index": i, **slot}
        _write_once(folder / f"{i:02}.start.json", request)
        try:
            trial = _execute(request)
            task = assess(trial["trace"], request)
            same(bindings(), spec["bindings"], "source changed")
            _write_once(folder / f"{i:02}.result.json", trial)
        except Exception as exc:
            _write_once(
                folder / f"{i:02}.failed.json",
                {
                    "request": digest(request),
                    "error": type(exc).__name__,
                    "elapsed_ns": time.perf_counter_ns() - started,
                },
            )
            raise
        print(i, slot["late"], slot["operation"], task["outcome"], task["ticks"], flush=True)
    _write_once(folder / "cost.json", {"elapsed_ns": time.perf_counter_ns() - started})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    run(parser.parse_args().folder)

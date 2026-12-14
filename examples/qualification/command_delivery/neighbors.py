"""Move one measured interruption by one slot, then regenerate the whole trial."""

import argparse
import time
from pathlib import Path

from nisayon.engine import pending_delivery
from nisayon.engine.contact_rules import assess, require, same
from nisayon.engine.io import digest, file_digest

from . import carry, handover, landing, observation, propagation
from .plan import PERIOD, PROTOCOL


def reference(folder):
    cases = {}
    for (origin, k), (request, trial) in handover.reference(folder).items():
        events = trial["events"]
        if events[k]["duration_ns"] >= 2 * PERIOD:
            continue
        for late in (k - 1, k + 1):
            cases[origin, late] = (request, trial, k)
    require(len(cases) == 8, "incomplete neighboring schedules")
    return cases


def manifest(bindings, cases):
    assignments = []
    for i, ((origin, late), (request, trial, k)) in enumerate(cases.items()):
        events = trial["events"]
        prefix = [e["duration_ns"] for e in events[: min(late, k)]]
        if late > k:
            prefix.append(PERIOD // 2)
        prefix.append(events[k]["duration_ns"])
        require(len(prefix) == late + 1 and PERIOD < prefix[-1] < 2 * PERIOD, "wrong shift")
        methods = propagation.ARMS
        shift = i % len(methods)
        for op in methods[shift:] + methods[:shift]:
            assignments.append(
                {
                    **{name: request[name] for name in ("name", "method", "condition", "recipe")},
                    "clock": "measured",
                    "stall": None,
                    "schedule": "skip",
                    "origin": origin,
                    "original_late": k,
                    "late": late,
                    "prefix_ns": prefix,
                    "operation": op,
                }
            )
    return {
        "phase": "neighbors",
        "contract": digest(PROTOCOL),
        "bindings": bindings,
        "nominal": handover.MEASURED,
        "assignments": assignments,
    }


def run(folder):
    from nisayon.engine.declarations import _write_once

    from . import native

    def bindings():
        modules = (handover, carry, observation, landing, propagation)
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
            trial = propagation._execute(request)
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

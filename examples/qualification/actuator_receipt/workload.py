"""Re-integrate the simulation on a common pair of service times per release."""

import argparse
import secrets
from pathlib import Path
from time import monotonic_ns

from nisayon.engine.command_delivery import CommandClock
from nisayon.engine.contact_rules import assess, require, same
from nisayon.engine.io import digest, file_digest

from . import schedule_review
from .plan import PERIOD


class _Schedule:
    def __init__(self, trace, gate):
        self.clock = CommandClock(PERIOD)
        self.trace, self.gate = trace, gate

    @property
    def available(self):
        return self.clock.available

    def advance(self, tick, elapsed):
        if self.available:
            require(self.trace[tick] is not None, "no observed service time")
            receive, self.service = self.trace[tick]
        else:
            self.service = None
        state, self.clock = self.clock.advance(tick, self.service)
        if state == "discard" and self.gate == "receiver" and receive <= PERIOD:
            state = "ready"
        return state, self


def execute(request, trace):
    from examples.qualification.command_delivery import native

    class Fixed(native._TimedPolicy):
        def __init__(self, policy, spec):
            super().__init__(policy, spec)
            self.clock = _Schedule(trace, spec["gate"])

        def step(self, packet, tick, now, *, modeled_elapsed_s):
            result = super().step(packet, tick, now, modeled_elapsed_s=modeled_elapsed_s)
            self.events[-1]["duration_ns"] = self.clock.service
            return result

    return native._local(native.acquire, _TimedPolicy=Fixed)(request)


def run(directory, phase):
    from examples.qualification.command_delivery import native
    from nisayon.engine.declarations import _write_once

    from .review import FOLDER, PINS

    started = monotonic_ns()

    def sources():
        return {
            **native.bindings(),
            "driver": file_digest(Path(__file__)),
            "timing_plan": file_digest(Path(schedule_review.__file__)),
        }

    frames = schedule_review.histories(FOLDER, PINS, phase)
    spec = schedule_review.manifest(sources(), secrets.token_hex(32), frames, phase)
    directory.mkdir(parents=True, exist_ok=False)
    _write_once(directory / "plan.json", spec)
    for i, slot in enumerate(spec["assignments"]):
        request = {"plan": digest(spec), "index": i, **slot}
        _write_once(directory / f"{i:02}.start.json", request)
        try:
            trial = execute(request, frames[slot["origin"]][2])
            task = assess(trial["trace"], request)
            same(sources(), spec["bindings"], "different driver")
            _write_once(directory / f"{i:02}.result.json", trial)
        except Exception as error:
            _write_once(
                directory / f"{i:02}.failed.json",
                {
                    "request": digest(request),
                    "error": type(error).__name__,
                    "elapsed_ns": monotonic_ns() - started,
                },
            )
            raise
        print(i, task["outcome"], task["ticks"], flush=True)
    _write_once(directory / "cost.json", {"elapsed_ns": monotonic_ns() - started})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--phase", choices=["workload", "boundary"], default="workload")
    args = parser.parse_args()
    run(args.directory, args.phase)

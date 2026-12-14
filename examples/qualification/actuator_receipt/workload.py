"""Re-integrate the simulation on a common pair of service times per release."""

import argparse
import gzip
import io
import secrets
from pathlib import Path
from time import monotonic_ns

from examples.qualification.command_delivery.audit import _audit, check_prefix
from nisayon.engine.command_delivery import CommandClock
from nisayon.engine.contact_rules import assess, pin, require, same
from nisayon.engine.io import decode_json, digest, file_digest
from nisayon.qualification.bundle import MAX_FILE_BYTES, _read_bundle

from .audit import audit
from .plan import PERIOD, SCHEMA


def histories(folder, pins):
    frames = {}
    for phase, indices in (("smoke", [1]), ("stall", [2, 7])):
        _, payload, sha = _read_bundle(folder / (phase + ".nisayon.zip"), schema=SCHEMA)
        same(sha, pins[phase], "different workload source")
        for index in indices:
            name = f"evidence/{index:02}."
            with gzip.GzipFile(fileobj=io.BytesIO(payload[name + "result.json.gz"])) as stream:
                data = stream.read(MAX_FILE_BYTES + 1)
            require(len(data) <= MAX_FILE_BYTES, "oversized trace")
            request = decode_json(payload[name + "start.json"])
            result = decode_json(data)
            record = audit(request, result)
            require(
                record["task"]["ticks"] == 800
                and request["delay"] == "after"
                and request["gate"] == "receiver",
                "missing history",
            )
            trace = []
            for row in result["rows"]:
                t = row["ingress"]["start"]
                trace.append(
                    None if row["job"] is None else [row["ack"]["validated"] - t, row["reply"] - t]
                )
            frames[f"{phase}/{index}"] = (request, result["trial"], trace)
    return frames


def manifest(bindings, run_id, frames):
    slots = []
    for name, (original, _, trace) in frames.items():
        for gate in ("reply", "receiver"):
            slots.append(
                {
                    key: original[key]
                    for key in ("condition", "recipe", "name", "method", "clock", "stall")
                }
                | {
                    "gate": gate,
                    "origin": name,
                    "trace": digest(trace),
                    "attempt": digest(original),
                }
            )
    return {
        "phase": "workload",
        "run_id": pin(run_id),
        "bindings": bindings,
        "assignments": slots,
        "contract": "Impose all measured service pairs by release. Regenerate every trajectory.",
    }


def verify(request, trial, frame):
    original, baseline, trace = frame
    decisions = []
    free = 0
    for k, event in enumerate(trial["events"]):
        now = k * PERIOD
        if free > now:
            same(event["duration_ns"], None, "busy sender ran a job")
            decisions.append("busy")
            continue
        require(trace[k] is not None, "unmeasured job")
        receive, reply = trace[k]
        same(event["duration_ns"], reply, "changed occupied time")
        free = now + reply
        ready = receive if request["gate"] == "receiver" else reply
        decisions.append("ready" if ready <= PERIOD else "discard")
    report = _audit(request, trial, decisions)
    # The state after the first changed proposal still uses its predecessor.
    until = len(decisions) - 1
    for k, event in enumerate(trial["events"]):
        if event["state"] != baseline["events"][k]["state"]:
            until = k
            break
    report["checked_prefix"] = check_prefix(baseline, trial, until)
    report["target"] = original["target"]
    return report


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


def run(directory):
    from examples.qualification.command_delivery import native
    from nisayon.engine.declarations import _write_once

    from .review import FOLDER, PINS

    started = monotonic_ns()

    def sources():
        return {**native.bindings(), "driver": file_digest(Path(__file__))}

    frames = histories(FOLDER, PINS)
    spec = manifest(sources(), secrets.token_hex(32), frames)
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
    run(parser.parse_args().directory)

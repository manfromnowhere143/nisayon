"""Separate updating the contact estimate from issuing a command."""

import argparse
import gzip
import io
import time
from pathlib import Path

from nisayon.engine import pending_delivery
from nisayon.engine.contact_rules import assess, require, same
from nisayon.engine.io import decode_json, digest, file_digest
from nisayon.qualification.bundle import MAX_FILE_BYTES, _read_bundle

from . import carry, handover
from .plan import PERIOD, PROTOCOL

PRIOR = "8dab7b5fef1565456b9b5d46d12acc547257238b18b5845cbe01511e6d2711b4"


def reference(folder):
    _, files, sha = _read_bundle(folder / "carry.nisayon.zip", schema=PROTOCOL["schema"])
    same(sha, PRIOR, "wrong state study")
    cases = carry.reference(folder)
    for i, slot in enumerate(decode_json(files["evidence/plan.json"])["assignments"]):
        if slot["other_updated"] and not slot["warm_updated"]:
            with gzip.GzipFile(
                fileobj=io.BytesIO(files[f"evidence/{i:02}.result.json.gz"])
            ) as stream:
                raw = stream.read(MAX_FILE_BYTES + 1)
            require(len(raw) <= MAX_FILE_BYTES, "oversized crossover record")
            cases[slot["origin"], slot["late"]]["updated"] = decode_json(raw)
    return cases


def manifest(bindings, cases):
    return {
        "phase": "observation",
        "contract": digest(PROTOCOL),
        "bindings": bindings,
        "nominal": PRIOR,
        "assignments": [
            pair["slot"] | {"schedule": "skip", "filter_update": update}
            for i, pair in enumerate(cases.values())
            for update in ((False, True) if i % 2 == 0 else (True, False))
        ],
    }


def _execute(request):
    from . import native

    proof = {}

    class Observe(native._TimedPolicy):
        def __init__(self, policy, spec):
            super().__init__(policy, spec)
            self.clock = handover._Schedule(spec)

        def checkpoint(self):
            return {
                "last_packet": self.policy.last_tick,
                "filter_s": self.policy.filter.last,
                "warm": self.controller.last_solution.tolist(),
                "accepted": self.supervisor.last.tolist(),
                "refusals": self.supervisor.repeats,
            }

        def step(self, packet, tick, now, *, modeled_elapsed_s):
            age = None if packet is None else round((now - packet.acquired_s) * 1e9) + PERIOD
            command, meta = super().step(packet, tick, now, modeled_elapsed_s=modeled_elapsed_s)
            event = self.events[-1]
            event.update(
                duration_ns=self.clock.service, budget_ns=self.clock.budget, age_at_edge_ns=age
            )
            if tick == request["late"] + 1:
                require(
                    event["state"] == "busy" and not event["solver"],
                    "unexpected control opportunity",
                )
                # Under skip, the controller cannot start a job for this
                # release. Give the estimator the latched input in the
                # fraction of that interval left after outstanding work.
                proof["before"] = self.checkpoint()
                start = time.perf_counter_ns()
                require(
                    native.valid_packet(packet, now) and packet.tick > self.policy.last_tick,
                    "invalid sample",
                )
                self.policy.last_tick = packet.tick
                if request["filter_update"]:
                    require(self.policy.filter.update(packet), "failed observation update")
                proof["update_ns"] = time.perf_counter_ns() - start
                proof["after"] = self.checkpoint()
                proof["sensor"] = event["sensor"]
            return command, meta

    trial = native._local(native.acquire, _TimedPolicy=Observe)(request)
    require(bool(proof), "missing state intervention")
    return {**trial, "observation": proof}


def run(folder):
    from nisayon.engine.declarations import _write_once

    from . import native

    def bindings():
        return {
            **native.bindings(),
            "driver": file_digest(Path(__file__)),
            "handover": file_digest(Path(handover.__file__)),
            "carry": file_digest(Path(carry.__file__)),
            "pending": file_digest(Path(pending_delivery.__file__)),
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
        print(
            i,
            slot["origin"],
            slot["late"],
            slot["filter_update"],
            trial["observation"]["update_ns"],
            task["outcome"],
            task["ticks"],
            flush=True,
        )
    _write_once(folder / "cost.json", {"elapsed_ns": time.perf_counter_ns() - started})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    run(parser.parse_args().folder)

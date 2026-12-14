"""Isolate the touchdown update at a release with no command solve."""

import argparse
import gzip
import io
import time
from pathlib import Path

from nisayon.engine import pending_delivery
from nisayon.engine.contact_rules import assess, require, same
from nisayon.engine.io import decode_json, digest, file_digest
from nisayon.qualification.bundle import MAX_FILE_BYTES, _read_bundle

from . import carry, handover, observation
from .plan import PERIOD, PROTOCOL

PRIOR = "ea2c8609c3a5b149476bec708b0763a6183e29e2ca9db3b0d62ffecdb4f634f4"


def reference(folder):
    _, files, sha = _read_bundle(folder / "observation.nisayon.zip", schema=PROTOCOL["schema"])
    same(sha, PRIOR, "wrong filter study")
    cases = observation.reference(folder)
    for i, slot in enumerate(decode_json(files["evidence/plan.json"])["assignments"]):
        if slot["filter_update"]:
            with gzip.GzipFile(
                fileobj=io.BytesIO(files[f"evidence/{i:02}.result.json.gz"])
            ) as stream:
                raw = stream.read(MAX_FILE_BYTES + 1)
            require(len(raw) <= MAX_FILE_BYTES, "oversized filter record")
            cases[slot["origin"], slot["late"]]["filter"] = decode_json(raw)
    return cases


def manifest(bindings, cases):
    return {
        "phase": "landing",
        "contract": digest(PROTOCOL),
        "bindings": bindings,
        "nominal": PRIOR,
        "assignments": [
            pair["slot"] | {"schedule": "skip", "defer": defer}
            for i, pair in enumerate(cases.values())
            for defer in ((False, True) if i % 2 == 0 else (True, False))
        ],
    }


class _BeforeSolve(Exception):
    """Local control transfer. Do not enter the solver or admit a command."""


def _stop(*args, **kwargs):
    raise _BeforeSolve


def _execute(request):
    from . import native

    proof = {}
    j = request["late"] + 1

    class Landing(native._TimedPolicy):
        def __init__(self, policy, spec):
            super().__init__(policy, spec)
            self.clock = handover._Schedule(spec)

        def snapshot(self, packet):
            anchor = self.controller.left_landing_anchor
            return {
                "tick": self.policy.last_tick,
                "force": float(packet.foot_wrench[0][2]),
                "reliable": bool(self.policy.filter.reliable[0]),
                "count": self.policy.landing_confirmations,
                "confirmed": self.policy.landing_confirmed,
                "delay": self.policy.phase_delay,
                "phase": self.policy.task_time,
                "anchor": None if anchor is None else anchor.tolist(),
            }

        def process(self, packet, tick, now):
            ctrl = self.controller
            worker = self.policy
            keep = (
                worker.landing_confirmations,
                worker.landing_confirmed,
                worker.phase_delay,
                ctrl.left_landing_anchor,
            )
            original = ctrl.solve
            ctrl.solve = _stop
            try:
                worker.step(packet, tick, now, modeled_elapsed_s=PERIOD / 1e9)
            except _BeforeSolve:
                pass
            else:
                raise ValueError("did not reach solver boundary")
            finally:
                ctrl.solve = original
            if request["defer"]:
                (
                    worker.landing_confirmations,
                    worker.landing_confirmed,
                    worker.phase_delay,
                    ctrl.left_landing_anchor,
                ) = keep

        def step(self, packet, tick, now, *, modeled_elapsed_s):
            age = None if packet is None else round((now - packet.acquired_s) * 1e9) + PERIOD
            command, meta = super().step(packet, tick, now, modeled_elapsed_s=modeled_elapsed_s)
            event = self.events[-1]
            event.update(
                duration_ns=self.clock.service, budget_ns=self.clock.budget, age_at_edge_ns=age
            )
            if tick == j:
                require(
                    event["state"] == "busy" and not event["solver"], "expected skipped command"
                )
                warm = self.controller.last_solution.tolist()
                guard = self.supervisor
                accepted = guard.last.tolist()
                start = time.perf_counter_ns()
                self.process(packet, tick, now)
                proof["update_ns"] = time.perf_counter_ns() - start
                require(guard.repeats == 2 and not self.port.used, "unexpected command work")
                same(accepted, guard.last.tolist(), "modified actuator memory")
                same(warm, self.controller.last_solution.tolist(), "modified warm start")
                proof["warm"] = warm
            if tick in (j - 1, j, j + 1):
                proof[str(tick)] = self.snapshot(packet)
            return command, meta

    trial = native._local(native.acquire, _TimedPolicy=Landing)(request)
    return {**trial, "landing": proof}


def run(folder):
    from nisayon.engine.declarations import _write_once

    from . import native

    def bindings():
        return {
            **native.bindings(),
            "driver": file_digest(Path(__file__)),
            "observation": file_digest(Path(observation.__file__)),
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
            slot["defer"],
            trial["landing"]["update_ns"],
            task["outcome"],
            task["ticks"],
            flush=True,
        )
    _write_once(folder / "cost.json", {"elapsed_ns": time.perf_counter_ns() - started})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    run(parser.parse_args().folder)

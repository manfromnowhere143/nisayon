"""Cross the warm start with the rest of the state after one discarded job."""

import argparse
import gzip
import io
import time
from itertools import product
from pathlib import Path

from nisayon.engine import pending_delivery
from nisayon.engine.contact_rules import assess, require, same
from nisayon.engine.io import decode_json, digest, file_digest
from nisayon.qualification.bundle import MAX_FILE_BYTES, _read_bundle

from . import handover
from .plan import PERIOD, PROTOCOL

NOMINAL = "20a415bee668dda3aa5ce629228ecb16a9eb4a058107de7c1f41fa501f840715"


def reference(folder):
    _, files, sha = _read_bundle(folder / "handover.nisayon.zip", schema=PROTOCOL["schema"])
    same(sha, NOMINAL, "wrong withheld-command history")
    slots = decode_json(files["evidence/plan.json"])["assignments"]
    cases = {}
    for i, slot in enumerate(slots):
        mode = slot["schedule"]
        if mode not in ("skip", "beyond") or slot["prefix_ns"][-1] >= 2 * PERIOD:
            continue
        key = (slot["origin"], slot["late"])
        pair = cases.setdefault(key, {})
        with gzip.GzipFile(fileobj=io.BytesIO(files[f"evidence/{i:02}.result.json.gz"])) as stream:
            raw = stream.read(MAX_FILE_BYTES + 1)
        require(len(raw) <= MAX_FILE_BYTES, "oversized withheld-command record")
        pair[mode] = decode_json(raw)
        if mode == "beyond":
            pair["slot"] = slot
    require(
        len(cases) == 4 and all(len(pair) == 3 for pair in cases.values()), "incomplete controls"
    )
    return cases


def manifest(bindings, cases):
    return {
        "phase": "carry",
        "contract": digest(PROTOCOL),
        "bindings": bindings,
        "nominal": NOMINAL,
        "assignments": [
            pair["slot"] | {"other_updated": other, "warm_updated": warm}
            for pair in cases.values()
            for other, warm in product((False, True), repeat=2)
        ],
    }


def _execute(request):
    from . import native

    proof = {}
    j = request["late"] + 1

    class Cross(native._TimedPolicy):
        def __init__(self, policy, spec):
            super().__init__(policy, spec)
            self.clock = handover._Schedule(spec)
            start = time.perf_counter_ns()
            ref, _ = native.native.brain.load_robot()
            self.twin = native._TimedPolicy(native.native._policy(ref, spec["recipe"]), spec)
            self.twin.clock = handover._Schedule(spec)
            same(self.twin.initial, self.initial, "different starting torque")
            self.shadow_ns = time.perf_counter_ns() - start

        def step(self, packet, tick, now, *, modeled_elapsed_s):
            age = None if packet is None else round((now - packet.acquired_s) * 1e9) + PERIOD
            command, meta = super().step(packet, tick, now, modeled_elapsed_s=modeled_elapsed_s)
            event = self.events[-1]
            event.update(
                duration_ns=self.clock.service, budget_ns=self.clock.budget, age_at_edge_ns=age
            )
            if tick > j:
                return command, meta
            start = time.perf_counter_ns()
            twin = self.twin
            twin.controller.offset = self.controller.offset
            if tick < j:
                other, _ = twin.step(packet, tick, now, modeled_elapsed_s=modeled_elapsed_s)
                require(other == command, "shadow command diverged")
                for field in ("state", "sensor", "status", "ok"):
                    same(twin.events[-1][field], event[field], "shadow history diverged")
                self.shadow_ns += time.perf_counter_ns() - start
                return command, meta

            # The second worker never processes this packet. Only its
            # actuator supervisor sees the missed edge and latches a refusal.
            guard = twin.supervisor
            backup, _ = guard.admit(guard.last, packet, now, (PERIOD + 1) / 1e9, False)
            same(backup.tolist(), event["torque"], "different fallback")
            same(guard.last.tolist(), self.supervisor.last.tolist(), "different accepted torque")
            require(
                event["state"] == "discard"
                and not event["release"]
                and guard.repeats == self.supervisor.repeats == 2,
                "different actuator state",
            )
            old = twin.controller.last_solution.copy()
            new = self.controller.last_solution.copy()
            ticks = [twin.policy.last_tick, self.policy.last_tick]
            if not request["other_updated"]:
                self.policy, self.supervisor = twin.policy, twin.supervisor
                self.port, self.controller = twin.port, twin.controller
            # Preserve the primary clock and full transcript under either choice.
            self.controller.last_solution = (new if request["warm_updated"] else old).copy()
            proof.update(
                before=old.tolist(),
                after=new.tolist(),
                selected=self.controller.last_solution.tolist(),
                packet_ticks=ticks,
                selected_tick=self.policy.last_tick,
                sensors=digest([v["sensor"] for v in twin.events]),
                commands=native.native._hash(
                    [v["torque"] for v in twin.events] + [backup.tolist()]
                ),
                shadow_ns=self.shadow_ns + time.perf_counter_ns() - start,
            )
            del self.twin
            return command, meta

    trial = native._local(native.acquire, _TimedPolicy=Cross)(request)
    require(bool(proof), "missing state intervention")
    return {**trial, "switch": proof}


def run(folder):
    from nisayon.engine.declarations import _write_once

    from . import native

    def bindings():
        return {
            **native.bindings(),
            "driver": file_digest(Path(__file__)),
            "handover": file_digest(Path(handover.__file__)),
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
            slot["other_updated"],
            slot["warm_updated"],
            task["outcome"],
            task["ticks"],
            flush=True,
        )
    _write_once(folder / "cost.json", {"elapsed_ns": time.perf_counter_ns() - started})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    run(parser.parse_args().folder)

"""One ordered native study in a new output directory. Never overwrite a start."""

import argparse
import time
from pathlib import Path

from nisayon.engine.contact_rules import assess, same
from nisayon.engine.declarations import _write_once
from nisayon.engine.io import decode_json, digest, file_digest

from . import native
from .plan import plan


def run(phase, folder, reservation=None):
    started = time.perf_counter_ns()
    bindings = {**native.bindings(), "driver": file_digest(Path(__file__))}
    params = {}
    if phase == "confirm":
        if reservation is None:
            raise ValueError("require an external reservation")
        params = decode_json(reservation.read_bytes())
        # A reservation is consumed once. Lost attempts remain visible.
        _write_once(reservation.with_suffix(".started.json"), {"reservation": digest(params)})
    manifest = plan(phase, bindings, **params)
    folder.mkdir(parents=True, exist_ok=False)
    _write_once(folder / "plan.json", manifest)
    for i, slot in enumerate(manifest["assignments"]):
        request = {"plan": digest(manifest), "index": i, **slot}
        _write_once(folder / f"{i:02}.start.json", request)
        try:
            trial = native.acquire(request)
            measured = assess(trial["trace"], request)
            same(
                {**native.bindings(), "driver": file_digest(Path(__file__))},
                bindings,
                "source changed",
            )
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
            slot["method"],
            slot["name"],
            slot["condition"]["mass_g"],
            measured["outcome"],
            measured["ticks"],
            trial["trace"]["cost"]["host_misses"],
            [(x["tick"], x["policy_ns"]) for x in trial["events"] if x["retry"]],
            flush=True,
        )
    _write_once(folder / "cost.json", {"elapsed_ns": time.perf_counter_ns() - started})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["smoke", "fixed", "challenge", "measured", "confirm"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--reservation", type=Path)
    args = parser.parse_args()
    run(args.phase, args.folder, args.reservation)

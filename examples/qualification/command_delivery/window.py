"""A finite challenge to the command clock. Read the baseline before assigning stalls."""

import argparse
import gzip
import io
import time
from pathlib import Path

from nisayon.engine.contact_rules import assess, integer, require, same
from nisayon.engine.io import decode_json, digest, file_digest
from nisayon.qualification.bundle import MAX_FILE_BYTES, _read_bundle

from .audit import check_prefix
from .plan import CASES, METHODS, PERIOD, PROTOCOL, arms

FIXED = "f727321abcb8ed8020e56342d059b98ca5ed8e3c1dacb1774f00887b2a9aef5f"
BLOCKS = ((1, 311), (2, 330))
FOLDER = (
    Path(__file__).resolve().parents[3] / "docs/experiments/results/command-delivery-2026-12-14"
)


def slots_lost(period, duration):
    """One unusable job plus all skipped release instants strictly inside it."""
    integer(period, 1, 10**12)
    integer(duration, 0, 10**15)
    return 0 if duration <= period else (duration + period - 1) // period


def predict(events, tick):
    previous = 0
    for event in reversed(events[:tick]):
        if event["source"] is not None:
            break
        previous += 1
    integer(previous, 0, 2)
    remaining = 2 - previous
    lost = slots_lost(PERIOD, PERIOD + 1)
    return {
        "prior_refusals": previous,
        "available_refusals": remaining,
        "forced_stop_at": tick + remaining + 1 if lost > remaining else None,
    }


def reference(folder):
    _, files, sha = _read_bundle(folder / "fixed.nisayon.zip", schema=PROTOCOL["schema"])
    same(sha, FIXED, "different nominal study")
    history = {}
    for i, slot in enumerate(arms(CASES, METHODS, "fixed")):
        if i // 4 in (1, 2):
            raw = files[f"evidence/{i:02}.result.json.gz"]
            with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
                data = stream.read(MAX_FILE_BYTES + 1)
            require(len(data) <= MAX_FILE_BYTES, "oversized reference")
            history[i // 4, slot["method"]] = decode_json(data)
    return history


def manifest(bindings, history):
    assignments = []
    for case, first in BLOCKS:
        for tick in range(first, first + 3):
            for slot in arms([CASES[case]], METHODS, "injected"):
                baseline = history[case, slot["method"]]
                assignments.append(
                    {
                        **slot,
                        "case": case,
                        "stall": tick,
                        "prediction": predict(baseline["events"], tick),
                    }
                )
    return {
        "phase": "window",
        "assignments": assignments,
        "contract": digest(PROTOCOL),
        "bindings": bindings,
        "nominal": FIXED,
    }


def verify(reference_trial, result, record):
    request = record["request"]
    tick = request["stall"]
    record["identical_prefix"] = check_prefix(reference_trial, result, tick)
    same(record["discarded"], [tick], "late output admitted")
    same(
        record["skips"],
        [tick + 1] if len(result["events"]) > tick + 1 else [],
        "wrong missed release",
    )
    bound = request["prediction"]["forced_stop_at"]
    if bound is not None:
        if record["end"] == "fall" and record["task"]["ticks"] <= bound:
            record["test"] = "competing_fall"
        else:
            same(
                [record["task"]["ticks"], record["end"]],
                [bound, "guard"],
                "expiry prediction failed",
            )
            record["test"] = "forced_expiry"
    else:
        record["test"] = "room_to_continue"
    resume = tick + 2
    record["first_available_admitted"] = (
        result["events"][resume]["source"] == resume if resume < len(result["events"]) else None
    )


def run_window(folder):
    from nisayon.engine.declarations import _write_once

    from . import native

    def bindings():
        return {**native.bindings(), "driver": file_digest(Path(__file__))}

    started = time.perf_counter_ns()
    frozen = manifest(bindings(), reference(FOLDER))
    folder.mkdir(parents=True, exist_ok=False)
    _write_once(folder / "plan.json", frozen)
    for i, slot in enumerate(frozen["assignments"]):
        request = {"plan": digest(frozen), "index": i, **slot}
        _write_once(folder / f"{i:02}.start.json", request)
        try:
            trial = native.acquire(request)
            task = assess(trial["trace"], request)
            same(bindings(), frozen["bindings"], "source changed")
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
        print(i, slot["method"], slot["stall"], task["outcome"], task["ticks"], flush=True)
    _write_once(folder / "cost.json", {"elapsed_ns": time.perf_counter_ns() - started})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    run_window(parser.parse_args().folder)

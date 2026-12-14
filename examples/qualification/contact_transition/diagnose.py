"""Retrospective observation of the existing supervisor. No changed decision or retry."""

import argparse
import time
from pathlib import Path
from unittest.mock import patch

from nisayon.engine.contact_rules import assess
from nisayon.engine.declarations import _write_once
from nisayon.engine.io import digest

from . import native
from .design import diagnostic_grid


def record(assignment):
    refused = []
    original = native.brain.Policy.step

    def observe(self, packet, tick, *args, **kwargs):
        command, meta = original(self, packet, tick, *args, **kwargs)
        if meta["guard"]["mode"] != "accepted":
            control = meta["controller"]
            refused.append(
                {
                    "tick": tick,
                    "status": control["status"],
                    "ok": control["ok"],
                    "normalized": control.get("max_normalized_constraint_residual"),
                    "iterations": control.get("iterations"),
                    "reasons": meta["guard"]["reasons"],
                    "terminate": meta["guard"]["terminate_unqualified"],
                }
            )
        return command, meta

    with patch.object(native.brain.Policy, "step", observe):
        trace = native.acquire(assignment)
    return {"trace": trace, "refused": refused}


def run(folder):
    folder.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter_ns()
    plan = {"bindings": native.bindings(), "assignments": diagnostic_grid()}
    _write_once(folder / "plan.json", plan)
    for i, slot in enumerate(plan["assignments"]):
        request = {"protocol": digest(plan), **slot}
        _write_once(folder / f"{i:02}.start.json", request)
        result = record(request)
        _write_once(folder / f"{i:02}.result.json", result)
        print(
            i,
            slot["name"],
            assess(result["trace"], request)["outcome"],
            result["refused"][-1],
            flush=True,
        )
    _write_once(folder / "cost.json", {"elapsed_ns": time.perf_counter_ns() - start})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    run(parser.parse_args().folder)

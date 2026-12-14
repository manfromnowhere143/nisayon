"""One absolute-tolerance comparison, including real guard admission on the retry."""

import argparse
import time
from pathlib import Path
from unittest.mock import patch

from nisayon.engine.contact_rules import assess, same
from nisayon.engine.declarations import _write_once
from nisayon.engine.io import digest, file_digest

from . import native, refine
from .design import refinement_grid


def charged(request):
    setup = native.osqp.OSQP.setup
    step = native.brain.Policy.step
    applied = []

    def absolute(solver, **kw):
        if kw["max_iter"] == 20000:
            same([kw["eps_abs"], kw["eps_rel"]], [1e-9, 1e-9], "unexpected second setup")
            kw.update(eps_abs=1e-5, eps_rel=0.0, max_iter=2000)
            applied.append({"settings": [kw["eps_abs"], kw["eps_rel"], kw["max_iter"]]})
        return setup(solver, **kw)

    def guarded(policy, packet, tick, *args, **kwargs):
        if policy.supervisor.repeats != 2 or applied:
            return step(policy, packet, tick, *args, **kwargs)
        start = time.perf_counter_ns()
        admit = policy.supervisor.admit

        def check(torque, packet, now, elapsed, feasible):
            if applied:
                ns = time.perf_counter_ns() - start
                applied[0].update(tick=tick, elapsed_ns=ns)
                elapsed = max(ns / 1e9, elapsed)
            return admit(torque, packet, now, elapsed, feasible)

        with patch.object(policy.supervisor, "admit", check):
            return step(policy, packet, tick, *args, **kwargs)

    with (
        patch.object(native.osqp.OSQP, "setup", absolute),
        patch.object(native.brain.Policy, "step", guarded),
    ):
        result = refine.observe(request)
    return {**result, "clock": applied}


def run(folder):
    folder.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter_ns()
    plan = {
        "bindings": native.bindings(),
        "intervention": file_digest(Path(refine.__file__)),
        "clock": file_digest(Path(__file__)),
        "assignments": refinement_grid()[1:3],
    }
    _write_once(folder / "plan.json", plan)
    for i, slot in enumerate(plan["assignments"]):
        request = {"protocol": digest(plan), **slot}
        _write_once(folder / f"{i:02}.start.json", request)
        result = charged(request)
        _write_once(folder / f"{i:02}.result.json", result)
        print(
            i,
            slot["name"],
            result["clock"],
            assess(result["trace"], request)["outcome"],
            flush=True,
        )
    _write_once(folder / "cost.json", {"elapsed_ns": time.perf_counter_ns() - start})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    run(parser.parse_args().folder)

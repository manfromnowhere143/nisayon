"""Single-process diagnostic. Never use this instrumentation in the campaign writer."""

import argparse
import time
from pathlib import Path
from unittest.mock import patch

from nisayon.engine.contact_rules import assess, same
from nisayon.engine.declarations import _write_once
from nisayon.engine.io import digest, file_digest

from . import native
from .design import refinement_grid
from .diagnose import record


def _problem(options, warm):
    return {
        "P": native._hash(options["P"].toarray()),
        "q": native._hash(options["q"]),
        "warm": None if warm is None else native._hash(warm),
        "A": options["A"].toarray().tolist(),
        "lower": [float(x) if native.np.isfinite(x) else None for x in options["l"]],
        "upper": [float(x) if native.np.isfinite(x) else None for x in options["u"]],
    }


def observe(request):
    step = native.brain.Policy.step
    setup = native.osqp.OSQP.setup
    solve = native.osqp.OSQP.solve
    hash_array = native._hash
    retry = []
    prefix = {}

    def watch(array):
        # The command computed at k is first applied at k+1. Compare the
        # entire prefix of the original censored trajectory, including k.
        if retry and isinstance(array, list) and len(array) >= retry[0]["tick"] + 1:
            key = "actions" if len(array[0]) == 29 else "states"
            prefix.setdefault(key, hash_array(array[: retry[0]["tick"] + 1]))
        return hash_array(array)

    def guarded(policy, packet, tick, *args, **kwargs):
        if policy.supervisor.repeats != 2 or retry:
            return step(policy, packet, tick, *args, **kwargs)
        original = policy.controller.solve

        def call(*params, **options):
            inputs = []
            outputs = []

            def capture_setup(solver, **kw):
                if inputs:
                    kw.update(eps_abs=1e-9, eps_rel=1e-9, max_iter=20000)
                inputs.append((dict(kw), policy.controller.last_solution))
                return setup(solver, **kw)

            def capture_solve(solver, **kw):
                result = solve(solver, **kw)
                outputs.append(result.x)
                return result

            with (
                patch.object(native.osqp.OSQP, "setup", capture_setup),
                patch.object(native.osqp.OSQP, "solve", capture_solve),
            ):
                first, info = original(*params, **options)
                if (
                    info["status"] not in ("solved", "solved inaccurate")
                    or info["ok"]
                    or (info.get("max_normalized_constraint_residual") or 0) <= 1
                ):
                    return first, info
                start = time.perf_counter_ns()
                revised, after = original(*params, **options)
                elapsed = time.perf_counter_ns() - start
            problems = [_problem(*x) for x in inputs]
            same(problems[0], problems[1], "refinement changed problem or warm start")
            retry.append(
                {
                    "tick": tick,
                    "problem": problems[0],
                    "again_sha256": digest(problems[1]),
                    "primal": [x.tolist() for x in outputs],
                    "first": info,
                    "second": after,
                    "second_call_ns": elapsed,
                }
            )
            return revised, after

        with patch.object(policy.controller, "solve", call):
            command, meta = step(policy, packet, tick, *args, **kwargs)
            if retry:
                retry[0]["policy_ns"] = round(meta["policy_wall_s"] * 1e9)
                retry[0]["admitted"] = meta["guard"]["mode"] == "accepted"
            return command, meta

    with patch.object(native.brain.Policy, "step", guarded), patch.object(native, "_hash", watch):
        result = record(request)
    return {**result, "retry": retry, "prefix": prefix}


def run(folder):
    folder.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter_ns()
    plan = {
        "bindings": native.bindings(),
        "intervention": file_digest(Path(__file__)),
        "assignments": refinement_grid(),
    }
    _write_once(folder / "plan.json", plan)
    for i, slot in enumerate(plan["assignments"]):
        request = {"protocol": digest(plan), **slot}
        _write_once(folder / f"{i:02}.start.json", request)
        result = observe(request)
        _write_once(folder / f"{i:02}.result.json", result)
        print(
            i,
            slot["name"],
            len(result["retry"]),
            assess(result["trace"], request)["outcome"],
            flush=True,
        )
    _write_once(folder / "cost.json", {"elapsed_ns": time.perf_counter_ns() - start})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    run(parser.parse_args().folder)

"""Read the stressed controller diagnostics without a solver or simulator."""

import math
import time
from pathlib import Path

from nisayon.engine.contact_review import validate_bindings
from nisayon.engine.contact_rules import assess, pin, require, same
from nisayon.engine.io import canonical_bytes, decode_json, digest, file_digest
from nisayon.qualification.bundle import _pack, _read_bundle, _sha

from .design import diagnostic_grid, refinement_grid

SCHEMA = "nisayon.g1.guard.v1"
METHOD = "1dac2276837630b074f5e24b8950ab4cc1eb109216c9f8af76900079edeb307c"
DEADLINE = "134effa346a32dc406697909594577bb9c9d4b3e49d95f42269bee11104af3a5"
GRIDS = {
    "diagnose": diagnostic_grid(),
    "refine": refinement_grid(),
    "deadline": refinement_grid()[1:3],
}


def normalized(problem, primal):
    """Independent original-unit constraint check. No optimality claim."""
    matrix = problem["A"]
    count = len(matrix)
    require(count in (104, 110, 116) and len(primal) == 59, "unexpected QP dimensions")
    residuals = []
    for i, (row, lo, hi) in enumerate(zip(matrix, problem["lower"], problem["upper"], strict=True)):
        value = math.fsum(a * x for a, x in zip(row, primal, strict=True))
        require(math.isfinite(value) and hi is not None, "invalid constraint")
        excess = max(0 if lo is None else lo - value, value - hi, 0)
        # Final 29 joint rows follow eight groups of five force constraints.
        tol = 0.01 if count - 69 <= i < count - 29 else 0.001
        residuals.append(excess / tol)
    return max(residuals)


def verify_retry(result, baseline, mode):
    changed = result["retry"]
    if not changed:
        same(result["trace"]["hashes"], baseline, "nontriggering trajectory changed")
        same(result["prefix"], {}, "unexpected alternate prefix")
        return None
    require(len(changed) == 1, "extra solve")
    q = changed[0]
    same(
        result["prefix"], {k: baseline[k] for k in ("states", "actions")}, "different incoming path"
    )
    problem = q["problem"]
    same(digest(problem), q["again_sha256"], "QP or warm start changed")
    for k in ("P", "q", "warm"):
        pin(problem[k])
    before, after = map(lambda x: normalized(problem, x), q["primal"])
    for name, measured in (("first", before), ("second", after)):
        require(
            math.isclose(
                measured, q[name]["max_normalized_constraint_residual"], abs_tol=1e-7, rel_tol=1e-8
            ),
            "original row check failed",
        )
    require(
        not q["first"]["ok"]
        and q["first"]["status"] in ("solved", "solved inaccurate")
        and before > 1,
        "unjustified retry",
    )
    require(
        [v["tick"] for v in result["refused"] if q["tick"] - 2 <= v["tick"] < q["tick"]]
        == [q["tick"] - 2, q["tick"] - 1],
        "wrong trigger",
    )
    clock = q["policy_ns"]
    if mode == "deadline":
        (sample,) = result["clock"]
        same(sample["settings"], [1e-5, 0.0, 2000], "solver budget changed")
        same(q["tick"], sample["tick"], "different command charged")
        clock = sample["elapsed_ns"]
    if q["admitted"]:
        require(
            after <= 1
            and q["second"]["ok"]
            and q["second"]["status"] in ("solved", "solved inaccurate")
            and (mode != "deadline" or clock <= 20_000_000),
            "unqualified correction",
        )
    return {
        "tick": q["tick"],
        "before": before,
        "after": after,
        "status": q["second"]["status"],
        "admitted": q["admitted"],
        "call_ns": q["second_call_ns"],
        "policy_ns": clock,
        "over_20_ms": clock > 20_000_000,
        "iterations": q["second"]["iterations"],
    }


def _derive(files, live, challenge):
    expected = {}
    for item in live["completed"]:
        slot = item["assignment"]
        expected[digest([slot["recipe"], slot["condition"]])] = item["hashes"]
    for item in challenge["trials"]:
        slot = item["slot"]
        if slot["command_mm"] == 30:
            expected[digest([slot["recipe"], slot["condition"]])] = item["hashes"]
    used = set()

    def get(name):
        key = f"evidence/{name}.json"
        used.add(key)
        return decode_json(files[key])

    report = {}
    for mode, grid in GRIDS.items():
        plan = get(mode + "/plan")
        validate_bindings(plan["bindings"])
        extra = {"intervention": METHOD} if mode != "diagnose" else {}
        if mode == "deadline":
            extra["clock"] = DEADLINE
        same(
            plan,
            {"assignments": grid, "bindings": live["plan"]["bindings"], **extra},
            "guard plan changed",
        )
        trials = []
        for i, slot in enumerate(grid):
            key = digest([slot["recipe"], slot["condition"]])
            request = get(f"{mode}/{i:02}.start")
            same(request, {"protocol": digest(plan), **slot}, "changed assignment")
            result = get(f"{mode}/{i:02}.result")
            trace = result["trace"]
            measured = assess(trace, request)
            refused = result["refused"]
            same(len(refused), trace["cost"]["guard_ticks"], "missing refusal")
            ticks = [v["tick"] for v in refused]
            require(
                ticks == sorted(set(ticks)) and ticks[0] == 0 and ticks[-1] < measured["ticks"],
                "refusal order",
            )
            stop = [v["tick"] for v in refused if v["terminate"]]
            same(stop, [measured["ticks"] - 1] if trace["end"] == "guard" else [], "guard exit")
            if stop:
                same(ticks[-3:], list(range(stop[0] - 2, stop[0] + 1)), "nonconsecutive refusals")
            retry = None
            if mode == "diagnose":
                if key in expected:
                    same(trace["hashes"], expected[key], "retrospective path changed")
                expected[key] = trace["hashes"]
            else:
                retry = verify_retry(result, expected[key], mode)
            trials.append(
                {
                    "slot": slot,
                    "cost": trace["cost"],
                    "metrics": measured,
                    "refusals": refused,
                    "retry": retry,
                }
            )
        report[mode] = {"trials": trials, "elapsed_ns": get(mode + "/cost")["elapsed_ns"]}
    same(sorted(used), sorted(files), "unassigned guard evidence")
    return report


def export_guards(folder, path, live, challenge):
    start = time.perf_counter_ns()
    files = {
        "evidence/" + mode + "/" + p.name: p.read_bytes()
        for mode in GRIDS
        for p in (folder / mode).glob("*.json")
    }
    files["assessment.json"] = canonical_bytes(_derive(files, live, challenge))
    index = {
        "schema": SCHEMA,
        "plan_sha256": digest(GRIDS),
        "files": {k: {"sha256": _sha(v), "bytes": len(v)} for k, v in files.items()},
    }
    with path.open("xb") as out:
        out.write(_pack({"bundle.json": canonical_bytes(index), **files}))
    end = time.perf_counter_ns()
    sha = file_digest(path)
    read_guards(path, sha, live, challenge)
    return {"sha256": sha, "export_ns": end - start, "review_ns": time.perf_counter_ns() - end}


def read_guards(path, expected, live, challenge):
    index, files, sha = _read_bundle(Path(path), schema=SCHEMA)
    same(sha, expected, "different guard packet")
    same(index["plan_sha256"], digest(GRIDS), "different guard assignments")
    saved = files.pop("assessment.json")
    report = _derive(files, live, challenge)
    require(canonical_bytes(report) == saved, "wrong numerical decision")
    return report

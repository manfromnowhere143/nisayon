"""Read the reference experiment without the simulation producer."""

import math
import re
import time
from fractions import Fraction
from pathlib import Path

from nisayon.engine.contact_reference import choose, dispatch, radius
from nisayon.engine.contact_review import validate_bindings
from nisayon.engine.contact_rules import assess, require, same
from nisayon.engine.io import canonical_bytes, decode_json, digest, file_digest
from nisayon.qualification.bundle import _pack, _read_bundle, _sha

from .design import service_grid

SCHEMA = "nisayon.g1.station.v1"
ADAPTERS = {
    "18": "595bd02c79b45abd9025ed4dffb4ae9e3731348b4db7dfd769285bd50e3afa63",
    "24": "e6cae38a14921c0a7572e9f3216894e9326fe41efbbd337b670a0b3282e85c10",
    "30": "11d6db1892250de13c04b9abd7879e8e46bc54017b9d49a0d6542901d889515d",
    "36": "097e825018d347ec6995a5a1e3d7ebc82743bd008e7b84b090978a3fc207ccc8",
    "42": "96682c741766194f194602c441122c1fb432e8e2c2f4cff258875873c233dee0",
}
DOMAIN = (18000, 42000)


def independent(actions, domain, error):
    """Check every endpoint and intervening open cell directly in target space."""
    lo, hi = domain
    if error is None:
        return all_targets(actions, lo, hi)
    error = Fraction(error)
    left, right = lo - error, hi + error
    cuts = sorted(
        {left, right}
        | {
            x + s * error
            for interval in [domain, *actions.values()]
            for x in interval
            for s in (1, -1)
            if left <= x + s * error <= right
        }
    )
    readings = cuts + [(u + v) / 2 for u, v in zip(cuts[:-1], cuts[1:], strict=True)]
    feasible = True
    cert = dispatch(actions, domain, error_um=error)
    for y in readings:
        lower = max(lo, y - error)
        upper = min(hi, y + error)
        feasible &= all_targets(actions, lower, upper)
        if cert["covered"]:
            a, b = actions[choose(cert, y)]
            require(a <= lower <= upper <= b, "policy chooses an incompatible command")
    if not cert["covered"]:
        y = Fraction(cert["witness_quarter_um"], 4)
        require(
            left <= y <= right and not all_targets(actions, max(lo, y - error), min(hi, y + error)),
            "counterexample failed",
        )
    same(cert["covered"], feasible, "independent interval audit disagrees")
    return feasible


def all_targets(actions, lower, upper):
    return any(a <= lower and b >= upper for a, b in actions.values())


def boundary(actions):
    result = radius(actions, DOMAIN)
    if result["status"] == "finite":
        half = result["radius_half_um"]
        require(
            independent(actions, DOMAIN, Fraction(half, 2))
            and not independent(actions, DOMAIN, Fraction(half + 1, 2)),
            "unverified radius",
        )
    cases = {}
    for name, error, spent, domain in (
        ("direct", 21000, 200, DOMAIN),
        ("shared_bias_cancelled", 2000, 200, DOMAIN),
        ("changed_datum", 42000, 200, DOMAIN),
        ("fixture", 1000, 200, DOMAIN),
        ("late_fixture", 1000, 400, DOMAIN),
        ("lost_carrier", None, 200, DOMAIN),
        ("narrow_without_reading", None, 200, (29000, 31000)),
    ):
        policy = dispatch(actions, domain, error_um=error)
        same(independent(actions, domain, error), policy["covered"], "coverage disagreement")
        cases[name] = {
            "error_um": error,
            "overhead_ms": spent,
            "domain_um": list(domain),
            "policy": policy,
            "feasible": policy["covered"] and spent + 3000 <= 3200,
        }
    return {"actions_um": actions, "boundary": result, "cases": cases}


def _derive(files, transfer):
    used = set()

    def get(label):
        key = f"evidence/{label}.json"
        used.add(key)
        return decode_json(files[key])

    plan = get("plan")
    validate_bindings(plan["sources"]["30"])
    same(
        plan,
        {
            "cells": service_grid(transfer),
            "sources": {k: dict(plan["sources"]["30"], adapter=v) for k, v in ADAPTERS.items()},
        },
        "different service experiment",
    )
    prefixes = {}
    observations = {}
    trials = []
    lost = []
    draws = set()
    for i, slot in enumerate(plan["cells"]):
        for attempt in range(2):
            label = f"{i:02}-{attempt}"
            request = get(label + ".start")
            draw = request["id"]
            require(re.fullmatch("[0-9a-f]{32}", draw) and draw not in draws, "trial identity")
            draws.add(draw)
            same(
                request,
                {**slot, "try": attempt, "protocol": digest(plan), "id": draw},
                "service assignment",
            )
            if f"evidence/{label}.result.json" in files:
                trace = get(label + ".result")
                break
            lost.append(request)
        else:
            raise ValueError("unresolved station sequence")
        metrics = assess(trace, request)
        kind = slot["study"]
        cmd = str(slot["command_mm"])
        item = {
            "slot": slot,
            "metrics_at_30_mm": metrics,
            "hashes": trace["hashes"],
            "cost": trace["cost"],
        }
        trials.append(item)
        if kind in ("joint", "software"):
            key = (kind, digest(slot["condition"]))
            hashes = trace["hashes"]
            current = (
                [hashes[k] for k in ("initial", "reset_to_task", "task_to_park")],
                digest(trace["rows"][:726]),
            )
            same(current, prefixes.setdefault(key, current), "prefix diverged before approach")
            series = observations.setdefault(kind, {}).setdefault(cmd, [])
            if trace["end"] == "horizon" and not (set(metrics["violations"]) - {"inspect"}):
                offsets = [
                    (Fraction(z) - Fraction(trace["plane"])) * 1000000
                    for r in trace["rows"][790:]
                    for z in r[16:18]
                ]
                series.append((math.floor(min(offsets)), math.ceil(max(offsets))))
    same(sorted(files), sorted(used), "unused station observations")
    result = {}
    for kind, commands in observations.items():
        ranges = {}
        for key, values in commands.items():
            if len(values) == 2:
                low = max(v[1] for v in values) - 8000
                high = min(v[0] for v in values) + 8000
                if low <= high:
                    ranges[key] = [low, high]
        result[kind] = boundary(ranges)
    return {"designs": result, "trials": trials, "interrupted": lost}


def export_service(folder, path, *, transfer=False):
    start = time.perf_counter_ns()
    files = {"evidence/" + p.name: p.read_bytes() for p in folder.glob("*.json")}
    evidence = _derive(files, transfer)
    files["assessment.json"] = canonical_bytes(evidence)
    index = {
        "schema": SCHEMA,
        "plan_sha256": digest(service_grid(transfer)),
        "files": {k: {"sha256": _sha(v), "bytes": len(v)} for k, v in files.items()},
    }
    with path.open("xb") as out:
        out.write(_pack({"bundle.json": canonical_bytes(index), **files}))
    end = time.perf_counter_ns()
    sha = file_digest(path)
    read_service(path, sha, transfer=transfer)
    elapsed = [
        decode_json(p.read_bytes())["cost_wall_s"]
        for p in (folder / "attempts").glob("*.result.json")
    ]
    return {
        "sha256": sha,
        "export_ns": end - start,
        "review_ns": time.perf_counter_ns() - end,
        "acquisition_s": elapsed,
    }


def read_service(path, expected, *, transfer=False):
    index, files, sha = _read_bundle(Path(path), schema=SCHEMA)
    same(sha, expected, "station checkpoint")
    same(index["plan_sha256"], digest(service_grid(transfer)), "different grid")
    saved = files.pop("assessment.json")
    actual = _derive(files, transfer)
    require(canonical_bytes(actual) == saved, "wrong station conclusion")
    return actual

"""Independent conventional screen and shared transport for the two scripts.

Only the signal definitions, measured primitives and task checks are shared with
the campaign. The ordinary comparison has no accepted-state writer.
"""

import re
import time
from pathlib import Path

from nisayon.engine.contact_review import validate_bindings
from nisayon.engine.contact_rules import BRAIN, RULE, assess, require, same
from nisayon.engine.io import canonical_bytes, decode_json, digest, file_digest
from nisayon.qualification.bundle import _pack, _read_bundle, _sha

from .design import grid
from .ordinary import schedule

SCHEMA = "nisayon.g1.conventional.v1"


def _vote(stage, cells):
    role, _, mode = grid()[stage]
    if mode == "changed_mapping":
        return "invalid"
    if mode not in ("ready", "slow"):
        return "unresolved"
    after = [r for r in cells if r["cell"] == ("parent" if role == "root" else "joint")]
    before = [r for r in cells if r["cell"] == "parent"]
    if any(x["metrics"]["violations"] for x in after):
        return "rejected"
    if any(x["metrics"]["ticks"] != 800 or x["metrics"]["violations"] for x in after + before):
        return "unresolved"
    if mode == "slow":
        return "rejected"
    if role == "screen":
        # Separate implementation of the finite paired gain.
        for old, new in zip(before, after, strict=True):
            if new["metrics"]["sustained_m"] - old["metrics"]["sustained_m"] < 0.005:
                return "rejected"
    return "supported"


def _read_script(files, mode, used):
    def get(name):
        key = f"evidence/{mode}/{name}.json"
        used.add(key)
        return decode_json(files[key])

    plan = get("plan")
    validate_bindings(plan["bindings"])
    same(
        plan,
        {
            "mode": mode,
            "brain": BRAIN,
            "bindings": plan["bindings"],
            "rule": RULE,
            "proposals": grid(),
            "assignments": list(schedule()),
        },
        "conventional schedule changed",
    )
    cache = {}
    draws = set()
    trials = []
    cells = [[] for _ in grid()]
    interrupted = []
    for index, slot in enumerate(schedule()):
        key = digest([slot["recipe"], slot["condition"]])
        if mode == "full" or key not in cache:
            for attempt in range(2):
                label = f"{index:03}-{attempt}"
                request = get(label + ".start")
                draw = request["draw"]
                require(re.fullmatch("[0-9a-f]{32}", draw) and draw not in draws, "invalid retry")
                draws.add(draw)
                same(
                    request,
                    {**slot, "protocol": digest(plan), "draw": draw, "try": attempt},
                    "wrong assignment",
                )
                if f"evidence/{mode}/{label}.result.json" not in files:
                    interrupted.append(request)
                    continue
                trace = get(label + ".result")
                rows = "evidence/signals/" + trace.pop("signals") + ".json"
                used.add(rows)
                trace["rows"] = decode_json(files[rows])
                same(
                    rows,
                    "evidence/signals/" + digest(trace["rows"]) + ".json",
                    "wrong observations",
                )
                metrics = assess(trace, request)
                item = {
                    "trial": label,
                    "metrics": metrics,
                    "hashes": trace["hashes"],
                    "cost": trace["cost"],
                }
                trials.append(item)
                cache[key] = item
                break
            else:
                raise ValueError("conventional screen incomplete")
        item = cache[key]
        cells[slot["stage"]].append({**slot, "source": item["trial"], "metrics": item["metrics"]})
    return {
        "trials": trials,
        "interrupted": interrupted,
        "cells": cells,
        "votes": [_vote(i, group) for i, group in enumerate(cells)],
    }


def _derive(files):
    used = set()
    reports = {mode: _read_script(files, mode, used) for mode in ("full", "reuse")}
    same(sorted(files), sorted(used), "unused conventional evidence")
    return reports


def export_scripts(source, target):
    """Coalesce equal sample arrays only after execution. Keep every acquisition receipt."""
    start = time.perf_counter_ns()
    files = {}
    elapsed = {}
    for mode in ("full", "reuse"):
        parent = Path(source) / mode
        elapsed[mode] = [
            decode_json(p.read_bytes())["cost_wall_s"]
            for p in sorted((parent / "attempts").glob("*.result.json"))
        ]
        for p in sorted(parent.glob("*.json")):
            value = decode_json(p.read_bytes())
            if p.name.endswith(".result.json"):
                rows = value.pop("rows")
                value["signals"] = digest(rows)
                files["evidence/signals/" + value["signals"] + ".json"] = canonical_bytes(rows)
            files[f"evidence/{mode}/{p.name}"] = canonical_bytes(value)
    assessment = _derive(files)
    files["assessment.json"] = canonical_bytes(assessment)
    index = {
        "schema": SCHEMA,
        "plan_sha256": digest([grid(), list(schedule())]),
        "files": {k: {"sha256": _sha(v), "bytes": len(v)} for k, v in files.items()},
    }
    with Path(target).open("xb") as output:
        output.write(_pack({"bundle.json": canonical_bytes(index), **files}))
    end = time.perf_counter_ns()
    expected = file_digest(target)
    read_scripts(target, expected)
    return {
        "sha256": expected,
        "acquisition_s": elapsed,
        "joint_export_ns": end - start,
        "joint_review_ns": time.perf_counter_ns() - end,
    }


def read_scripts(path, expected):
    index, files, sha = _read_bundle(Path(path), schema=SCHEMA)
    same(sha, expected, "wrong conventional pin")
    same(index["plan_sha256"], digest([grid(), list(schedule())]), "wrong conventional plan")
    saved = files.pop("assessment.json")
    actual = _derive(files)
    require(canonical_bytes(actual) == saved, "wrong conventional assessment")
    return actual


def compare(scripts, screen):
    """Match by job, never merely by final vote."""
    same(
        [(s["role"], s["candidate"], s["mode"]) for s in screen["stages"]],
        grid(),
        "different proposals",
    )
    by_source = {t["source"]: t for t in screen["completed"]}
    votes = []
    for mode, report in scripts.items():
        current = {t["trial"]: t for t in report["trials"]}
        for i, stage in enumerate(screen["stages"]):
            for left, right in zip(report["cells"][i], stage["cells"], strict=True):
                for key in ("recipe", "cell", "condition", "metrics"):
                    same(left[key], right[key], "unmatched " + key)
                same(
                    current[left["source"]]["hashes"],
                    by_source[right["source"]]["hashes"],
                    "different trajectories",
                )
        votes.append((mode, report["votes"]))
    votes.append(("engine", [s["outcome"] for s in screen["stages"]]))
    return {
        mode: {
            "votes": decisions,
            "disagreements": [
                i for i, (x, y) in enumerate(zip(decisions, votes[0][1], strict=True)) if x != y
            ],
        }
        for mode, decisions in votes
    }

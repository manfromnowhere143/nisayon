"""Compare uninterrupted and recovered worlds including changed decisions."""

import gzip
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import numpy as np

from nisayon.engine.io import canonical_bytes, decode_json, digest, file_digest, write_json

from .g1 import SCENARIOS
from .session import PERIOD_NS
from .world import World

CUTS = {"nominal": (300, 500), "compound": (235,), "deadline": (227,)}


def _require_equal(left, right, where):
    if canonical_bytes(left) != canonical_bytes(right):
        raise ValueError(f"divergence in {where}")


def _reference(world, folder, summary):
    if file_digest(folder / "manifest.json") != summary["manifest_sha256"]:
        raise ValueError("wrong native manifest")
    with np.load(folder / "physics.npz", allow_pickle=False) as store:
        states = store["states"]
    if states[0].tobytes() != world.integration().tobytes():
        raise ValueError("initial state mismatch")
    lines = (folder / "policy.jsonl").read_bytes().splitlines()
    if len(lines) + 1 != len(states) or len(lines) != summary["compared_releases"]:
        raise ValueError("reference count mismatch")
    for tick, line in enumerate(lines):
        row = decode_json(line)
        decision = world.step()
        if world.integration().tobytes() != states[tick + 1].tobytes():
            raise ValueError(f"native state mismatch at {tick}")
        if world._rows[-1]["observation"] != digest(row["observation"]):
            raise ValueError(f"native input mismatch at {tick}")
        _require_equal(decision["issued"], row["command"], "command")
        _require_equal(decision["scheduled_this_interval"], row["applied_command"], "schedule")
    _require_equal(
        world.measurements, decode_json((folder / "truth.json").read_bytes()), "measurements"
    )
    _require_equal(
        world.outcome(),
        {"execution_end": summary["execution_end"], **summary["replay"]["evaluation"]},
        "outcome",
    )
    # The session pin chains every observation, decision and controller memory readout.
    _require_equal(world.timeline[-1]["policy_prefix"], summary["prefix_sha256"], "policy")


def difference(parent, changed, cut):
    if min(len(parent), len(changed)) <= cut or parent[:cut] != changed[:cut]:
        raise ValueError("missing decision or earlier disagreement")
    if (
        parent[cut]["observation"] != changed[cut]["observation"]
        or parent[cut]["proposal"] != changed[cut]["proposal"]
    ):
        raise ValueError("intervention changed an earlier input")
    if any(parent[cut][k] != changed[cut][k] for k in ("drive", "physics", "scheduled")):
        raise ValueError("lost one-period delay")
    return {
        key: next(
            (
                j
                for j in range(cut, min(len(parent), len(changed)))
                if parent[j][key] != changed[j][key]
            ),
            None,
        )
        for key in parent[cut]
    }


def _finish(world, override):
    if override is not None:
        world.step(validation_ns=override)
    world.advance()
    return {"timeline": world.timeline, "outcome": world.outcome()}


def _cut(folder, name, reference, tick):
    ns = PERIOD_NS if name == "deadline" else PERIOD_NS + 1
    start = perf_counter()
    parent = World(name).advance(tick)
    recipe = parent.checkpoint()
    pin = sha256(recipe).hexdigest()
    costs = {"prefix_and_checkpoint": perf_counter() - start}
    (folder / "boundary.json").write_bytes(recipe)
    t0 = perf_counter()
    cold = World.restore(recipe, expected_sha256=pin)
    costs["restore"] = perf_counter() - t0
    t0 = perf_counter()
    fresh = World(name).advance(tick)
    if fresh.checkpoint() != recipe:
        raise ValueError("new reset did not reach the same cut")
    changed = _finish(fresh, ns)
    costs["changed_from_reset"] = perf_counter() - t0
    del fresh
    rows = []
    for origin, root in (("live", parent), ("recovered", cold)):
        for treatment, target, override in (
            ("unchanged", reference, None),
            ("changed", changed, ns),
        ):
            t0 = perf_counter()
            child = root.fork()
            t1 = perf_counter()
            observed = _finish(child, override)
            t2 = perf_counter()
            _require_equal(observed, target, f"{name} {tick} {origin} {treatment}")
            if recipe != root.checkpoint():
                raise ValueError("child mutated its parent")
            rows.append(
                {
                    "origin": origin,
                    "treatment": treatment,
                    "copied_s": t1 - t0,
                    "execution_s": t2 - t1,
                    "check_s": perf_counter() - t2,
                    "suffix_releases": child.tick - tick,
                    "whole_run_sha256": digest(observed),
                }
            )
            del child
    first = difference(reference["timeline"], changed["timeline"], tick)
    with (folder / "changed.json.gz").open("xb") as stream:
        stream.write(gzip.compress(canonical_bytes(changed), mtime=0))
    return {
        "scenario": name,
        "tick": tick,
        "override_ns": ns,
        "checkpoint_sha256": pin,
        "bytes": len(recipe),
        "first_different_interval": first,
        "reference_sha256": digest(reference),
        "changed_sha256": digest(changed),
        "changed_outcome": changed["outcome"],
        "changed_releases": len(changed["timeline"]),
        "paths": rows,
        "cost_s": costs,
    }


def run_branches(directory: Path, sources: Path):
    start = perf_counter()
    directory.mkdir(parents=True, exist_ok=False)
    summaries = decode_json((sources / "g1.json").read_bytes())
    runs = []
    for name, summary in zip(SCENARIOS, summaries, strict=True):
        if name != summary["scenario"]:
            raise ValueError("missing or reordered G1 reference")
        t0 = perf_counter()
        world = World(name)
        _reference(world, sources / name, summary)
        reference = {"timeline": world.timeline, "outcome": world.outcome()}
        del world
        with (directory / f"{name}.json.gz").open("xb") as stream:
            stream.write(gzip.compress(canonical_bytes(reference), mtime=0))
        reference_s = perf_counter() - t0
        print(name, "reference matched", flush=True)
        for tick in CUTS[name]:
            folder = directory / f"{name}-{tick}"
            folder.mkdir()
            result = _cut(folder, name, reference, tick)
            write_json(folder / "result.json", result)
            runs.append({"reference_check_s": reference_s, **result})
            print(
                name,
                tick,
                result["first_different_interval"],
                result["changed_outcome"]["outcome"],
                flush=True,
            )
    write_json(directory / "branches.json", {"runs": runs, "wall_s": perf_counter() - start})
    return runs

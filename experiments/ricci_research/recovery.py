"""Enumerate timing interventions without importing any recorded future into the policy."""

from hashlib import sha256
from itertools import combinations
from pathlib import Path
from time import perf_counter

from nisayon.engine.io import canonical_bytes, digest, write_json

from .session import PERIOD_NS
from .world import World

WINDOW = tuple(range(225, 231))


def forced_stop(slots):
    return any(not set(slots).intersection(WINDOW[j : j + 3]) for j in range(4))


def _finish(world, slots):
    if world.tick != WINDOW[0] or not set(slots) <= set(WINDOW):
        raise ValueError("invalid intervention")
    guards = []
    for tick in WINDOW:
        if world.ended:
            break
        decision = world.step(validation_ns=PERIOD_NS if tick in slots else None)
        guards.append(decision["guard"]["reasons"])
    world.advance()
    result = world.outcome()
    if forced_stop(slots) and (
        world.tick > 231 or result["execution_end"] != "protective_continuation_exhausted"
    ):
        raise ValueError("refusal bound contradicted")
    timeline = world.timeline
    return {
        "timely": list(slots),
        "reasons": guards,
        "releases": world.tick,
        "motion_sha256": digest([row["physics"] for row in timeline]),
        "timeline_sha256": digest(timeline),
        "outcome": result,
    }


def recover(directory: Path):
    started = perf_counter()
    directory.mkdir(parents=True, exist_ok=False)
    root = World("deadline").advance(WINDOW[0])
    boundary = root.checkpoint()
    (directory / "boundary.json").write_bytes(boundary)
    setup = perf_counter() - started
    rows = []
    with (directory / "attempts.jsonl").open("xb") as log:
        for budget in range(7):
            level = []
            for slots in combinations(WINDOW, budget):
                t0 = perf_counter()
                row = _finish(root.fork(), slots)
                if root.checkpoint() != boundary:
                    raise ValueError("search changed the parent")
                record = {"wall_s": perf_counter() - t0, **row}
                log.write(canonical_bytes(record) + b"\n")
                log.flush()
                rows.append(record)
                level.append(row)
            print(budget, len(level), sum(r["outcome"]["completed"] for r in level), flush=True)
            if any(r["outcome"]["completed"] for r in level):
                break
    search = perf_counter() - started - setup
    full = next((r for r in rows if r["timely"] == list(WINDOW)), None)
    if full is None:
        full = _finish(root.fork(), WINDOW)
    nominal = World("nominal").advance()
    if (
        full["motion_sha256"] != digest([r["physics"] for r in nominal.timeline])
        or full["outcome"] != nominal.outcome()
    ):
        raise ValueError("restored nominal control did not reproduce")
    control = perf_counter() - started - setup - search
    repeats = []
    for flag in (True, False):
        selected = next((r for r in level if r["outcome"]["completed"] is flag), None)
        if selected is None:
            continue
        t0 = perf_counter()
        fresh = World("deadline").advance(WINDOW[0])
        if fresh.checkpoint() != boundary or _finish(fresh, selected["timely"]) != selected:
            raise ValueError("fresh execution disagrees")
        repeats.append(
            {
                "timely": selected["timely"],
                "timeline_sha256": selected["timeline_sha256"],
                "wall_s": perf_counter() - t0,
            }
        )
    result = {
        "boundary_sha256": sha256(boundary).hexdigest(),
        "prefix_s": setup,
        "search_s": search,
        "full_and_nominal_s": control,
        "total_s": perf_counter() - started,
        "assignments": rows,
        "all_timely": full,
        "fresh": repeats,
    }
    write_json(directory / "recovery.json", result)
    return result

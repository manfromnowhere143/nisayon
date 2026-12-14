"""Run the exposed comparison, or a new live sequence after the comparison."""

import argparse
import time
from pathlib import Path

from nisayon.engine import contact_transition as engine
from nisayon.engine.contact_review import review
from nisayon.engine.contact_rules import ROOT, require, same
from nisayon.engine.declarations import _write_once
from nisayon.engine.io import decode_json

from . import native
from .design import DEVELOPMENT, TERMINAL, grid


def winner(report):
    """Development selection never reads a confirmation sample."""
    stages = report["stages"]
    same([(s["role"], s["candidate"], s["mode"]) for s in stages], grid(), "different screen")
    options = [
        (min(s["gain_m"]), -s["candidate"]["mu_milli"], s["candidate"])
        for s in stages[1:6]
        if s["outcome"] == "supported" and s["candidate"]["mu_milli"] != 600
    ]
    return max(options)[2] if options else None


def submit(store, state, role, candidate, mode="ready"):
    parent = state["accepted_development"]
    enrolled = engine.enroll(
        store,
        role,
        candidate,
        commission=mode,
        expected_checkpoint=state["checkpoint"],
        expected_parent=parent and parent["receipt"],
    )
    state = engine.resume(
        store, native, enrollment=enrolled["enrollment"], expected_checkpoint=enrolled["checkpoint"]
    )
    stage = state["stages"][-1]
    print(role, candidate, mode, stage["outcome"], stage["reason"], stage["gain_m"], flush=True)
    return state


def read_result(folder):
    record = decode_json((folder / "pin.json").read_bytes())
    return review(
        folder / "campaign.nisayon.zip",
        expected_checkpoint=record["checkpoint"],
        expected_campaign=record["campaign"],
    )


def run(folder, mode, screen=None):
    folder.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter_ns()
    chosen = winner(read_result(screen)) if mode == "live" else None
    store = folder / "store"
    state = engine.create(
        store,
        native,
        development=DEVELOPMENT[:1] if mode == "smoke" else DEVELOPMENT,
        terminal=TERMINAL,
    )
    setup = time.perf_counter_ns()
    state = submit(store, state, "root", ROOT)
    if state["accepted_development"]:
        if mode == "fixed":
            for role, candidate, inspection in grid()[1:]:
                state = submit(store, state, role, candidate, inspection)
        elif mode == "live":
            if chosen:
                state = submit(store, state, "change", chosen)
            current = state["accepted_development"]["recipe"]
            state = submit(store, state, "change", dict(current, lift_mm=80))
            state = submit(store, state, "confirm", state["accepted_development"]["recipe"])
        else:
            state = submit(store, state, "screen", dict(ROOT, lift_mm=70))
    finish = time.perf_counter_ns()
    result = engine.export(
        store, folder / "campaign.nisayon.zip", expected_checkpoint=state["checkpoint"]
    )
    exported = time.perf_counter_ns()
    _write_once(folder / "pin.json", result)
    same(read_result(folder), state, "cold review diverged")
    reviewed = time.perf_counter_ns()
    _write_once(
        folder / "cost.json",
        {
            "mode": mode,
            "declare_ns": setup - start,
            "execute_ns": finish - setup,
            "export_ns": exported - finish,
            "review_ns": reviewed - exported,
            "total_ns": reviewed - start,
        },
    )
    print(result, flush=True)
    return state


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["smoke", "fixed", "live"])
    parser.add_argument("directory", type=Path)
    parser.add_argument("--screen", type=Path)
    opts = parser.parse_args()
    require(bool(opts.screen) == (opts.mode == "live"), "--screen required only for live")
    run(opts.directory, opts.mode, opts.screen)

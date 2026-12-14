"""Frozen G1 study frames. Does not import a solver or simulator."""

from examples.qualification.contact_transition.design import refinement_grid
from nisayon.engine.contact_rules import ROOT, RULE, identity, require
from nisayon.engine.io import digest

PERIOD = 20_000_000
METHODS = ("original", "dense", "immediate", "last")
CASES = refinement_grid()
PROTOCOL = {
    "schema": "nisayon.g1.command_delivery.v1",
    "period_ns": PERIOD,
    "task": RULE,
    "miss": "skip occupied releases, discard late result, local bounded continuation",
    "retry": "same QP, solved status and normalized row error above one",
    "timing": "inclusive through guarded command return on a local monotonic clock",
    "selection": "retain all eight on both clocks without host misses, then least intervention",
}


def arms(slots, methods, clock):
    for i, slot in enumerate(slots):
        for method in methods[i % len(methods) :] + methods[: i % len(methods)]:
            yield {**slot, "method": method, "clock": clock, "stall": None}


def grid(phase, *, winner=None, panel=None):
    if phase in ("fixed", "measured"):
        return list(arms(CASES, METHODS, phase))
    if phase == "smoke":
        return list(arms(CASES[2:3], ("original", "last"), "fixed"))
    if phase == "challenge":
        return [
            {**CASES[i], "method": "last", "clock": "injected", "stall": s}
            for i, s in ((1, "retry"), (2, "retry"), (0, 120))
        ]
    require(phase == "confirm" and winner in METHODS[1:], "unknown terminal arm")
    require(
        len(panel) == 4 and [p["mass_g"] for p in panel] == [160, 190, 210, 240], "payload panel"
    )
    exposed = {identity(s["condition"]) for s in CASES}
    require(len({identity(p) for p in panel} - exposed) == 4, "repeated confirmation condition")
    require(len({p["seed"] for p in panel}) == 4, "seed reused")
    out = []
    for i, condition in enumerate(panel):
        out.append(
            dict(
                name="parent",
                condition=condition,
                recipe=ROOT,
                method="original",
                clock="measured",
                stall=None,
            )
        )
        for slot in CASES[:2]:
            pair = ("original", winner) if i % 2 == 0 else (winner, "original")
            out.extend(arms([{**slot, "condition": condition}], pair, "measured"))
    return out


def plan(phase, bindings, *, winner=None, panel=None, selection=None):
    if phase != "confirm":
        require(winner is None and panel is None and selection is None, "unexpected terminal data")
    return {
        "contract": digest(PROTOCOL),
        "phase": phase,
        "bindings": bindings,
        "winner": winner,
        "panel": panel,
        "selection": selection,
        "assignments": grid(phase, winner=winner, panel=panel),
    }

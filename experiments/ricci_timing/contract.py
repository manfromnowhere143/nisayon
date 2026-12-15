"""The exposed 50 Hz comparison. No native dependencies in this module."""

import math
from pathlib import Path

from examples.qualification.command_delivery.audit import LIMITS
from nisayon.engine.contact_rules import ROOT, require, same
from nisayon.engine.io import digest, file_digest
from nisayon.qualification.models import fields

PERIOD = 20_000_000
WAIT = 30_000_000
HORIZON = 800
WINDOW = tuple(range(225, 231))
CASES = {
    "ordinary": ("none", WINDOW),
    "A": ("before", (225, 228)),
    "B": ("before", (226, 228)),
    "C": ("after", (226, 228)),
    "D": ("before", (227, 228)),
    "E": ("before", (227, 230)),
}
ORDER = [*CASES, *reversed(CASES)]
HERE = Path(__file__).parent
ASSIGNMENT = {"condition": {"seed": 11, "mass_g": 150}, "recipe": ROOT}


# Explicit source dependencies for the service adapter and the wire contract.
DEPENDENCIES = (
    "experiments/ricci_brain01/uv.lock",
    "experiments/ricci_research/session.py",
    "examples/qualification/contact_transition/native.py",
    "examples/qualification/actuator_receipt/receiver.py",
    "examples/qualification/command_delivery/audit.py",
    "src/nisayon/engine/io.py",
    "src/nisayon/engine/contact_rules.py",
    "src/nisayon/qualification/models.py",
)


def job_key(job):
    """Allow the offline reader to check dispatch without disclosing sensor samples."""
    return digest({**job, "observation": digest(job["observation"])})


def sources():
    return {name: file_digest(HERE.parents[1] / name) for name in DEPENDENCIES} | {
        name: file_digest(HERE / name)
        for name in ("PLAN.md", "contract.py", "plant.py", "worker.py", "channel.py", "run.py")
    }


def hold(case, tick):
    side, slots = CASES[case]
    return side if tick in WINDOW and tick not in slots else "none"


def vector(values):
    require(isinstance(values, list) and len(values) == len(LIMITS), "wrong actuator count")
    for x, limit in zip(values, LIMITS, strict=True):
        require(type(x) in (int, float) and math.isfinite(x) and abs(x) <= limit, "invalid torque")
    return values


def backup(last, velocity):
    return [
        min(limit, max(-limit, x - 1.5 * v))
        for limit, x, v in zip(LIMITS, last, velocity, strict=True)
    ]


def proposal(reply, key, tick):
    fields(
        reply, {"key", "tick", "torque", "accept", "release", "entry", "returned", "cpu", "sent"}
    )
    same([reply["key"], reply["tick"]], [key, tick], "stale or unrelated result")
    for k in ("entry", "returned", "cpu", "sent"):
        require(type(reply[k]) is int and reply[k] >= 0, "invalid worker clock")
    require(reply["entry"] <= reply["returned"] <= reply["sent"], "worker event order")
    require(type(reply["accept"]) is bool and type(reply["release"]) is bool, "invalid action")
    require(not reply["release"] or reply["accept"], "release without admission")
    vector(reply["torque"])
    return digest(reply)


def request(epoch, tick, target, case, last, repeats, observation):
    return {
        "epoch": epoch,
        "tick": tick,
        "target": target,
        "hold": hold(case, tick),
        "last": last,
        "repeats": repeats,
        "observation": observation,
    }


def decision(reply, fallback):
    if reply and reply["accept"]:
        return {"torque": reply["torque"], "accept": True, "release": reply["release"]}
    return {"torque": fallback, "accept": False, "release": False}


def startup(torque):
    return {"torque": vector(torque), "accept": False, "release": False}

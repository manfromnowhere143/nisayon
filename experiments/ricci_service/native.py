"""Reconstruct one service from reset. The only recorded inputs are timing and feedback."""

from dataclasses import dataclass
from importlib.metadata import version

from examples.qualification.contact_transition.native import bindings
from nisayon.engine.contact_rules import assess, require, same
from nisayon.engine.io import digest

from ..ricci_recovery import service
from ..ricci_state import trial, worker
from ..ricci_timing.contract import PERIOD, backup, decision, request, startup
from ..ricci_timing.plant import check_assets
from ..ricci_warning import runtime


@dataclass(frozen=True, slots=True)
class Sample:
    tick: int
    acquired_s: float
    delivered_s: float
    valid: tuple[bool, ...]


def instrument(name, spec, packet):
    epoch = digest(spec)
    if name == "N122":
        return worker.Instrument(epoch, spec["arm"])
    expected = {diag["tick"]: times["qp"] for diag, times, _ in packet["jobs"]}
    impl = runtime.Instrument if name in ("N125", "N126") else service.Instrument
    return impl(epoch, spec["arm"], spec, expected=expected)


def plant_for(spec, initial):
    # Frozen trial.simulation builds a fresh, recipe-specific Plant class per call.
    return trial.simulation(spec).__globals__["Plant"](initial)


def reconstruct(name, spec, packet, result, plan):
    same(bindings(), plan["native"], "different native environment")
    if name != "N122":
        same(version("piqp"), plan["piqp"], "different PIQP")
    check_assets()
    record = packet["record"]
    policy = instrument(name, spec, packet)
    last = policy.controller.initial
    same(last, record["initial"], "startup changed")
    plant = plant_for(spec, last)
    pending = startup(last)
    streak = 0
    logs = iter(packet["jobs"])
    samples = []
    epoch = digest(spec)
    end = None
    for j, row in enumerate(record["events"]):
        require(end is None, "extra interval")
        target = record["origin"] + j * PERIOD
        plant.latch(pending)
        same(digest(pending), row["applied"], f"latch at {j}")
        obs = plant.observation(j)
        same(digest(obs), row["sensor"], f"sensor at {j}")
        samples.append(
            None
            if obs is None
            else Sample(obs["tick"], obs["acquired_s"], obs["delivered_s"], tuple(obs["valid"]))
        )
        velocity = [0.0] * 29 if obs is None else list(obs["joint_velocity"])
        same(velocity, row["velocity"], f"backup input at {j}")
        selected = None
        slot = row["job"]
        if slot is not None:
            job = request(epoch, j, target, spec["case"], last, streak, obs)
            job["hold"] = "before" if j in spec["holds"] else "none"
            diag, times, feedback = next(logs)
            fresh = policy.compute(job)
            msg = slot["reply"]
            same(fresh, {k: msg[k] for k in fresh}, f"worker command at {j}")
            if name in ("N125", "N126"):
                same(policy.times["warning"], times["warning"], f"warning at {j}")
            resolved = policy.resolve(msg, feedback, times["receipt"])
            same(resolved, diag, f"estimator, guard or numerical state at {j}")
            if slot["validated"] <= target + PERIOD:
                selected = fresh
        motion = plant.advance(j)
        same(motion, {k: row[k] for k in motion}, f"drive or physics at {j}")
        pending = decision(selected, backup(last, velocity))
        same(pending, row["issued"], f"selection at {j}")
        if pending["accept"]:
            last, streak = pending["torque"], 0
        else:
            streak += 1
        end = plant.end(streak)
    require(end is not None and next(logs, None) is None, "incomplete reconstruction")
    trace = plant.trace(spec, end, record["trace"]["cost"])
    same(trace, record["trace"], "changed native trace")
    same(assess(trace, spec), result, "changed service verdict")
    return tuple(samples)

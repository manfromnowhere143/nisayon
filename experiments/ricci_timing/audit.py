"""Rebuild the actual delivery sequence on an absolute clock without loading MuJoCo."""

from hashlib import sha256
from math import isfinite
from struct import pack

from examples.qualification.command_delivery.audit import LIMITS
from nisayon.engine.contact_rules import assess, pin, require, same
from nisayon.engine.io import digest
from nisayon.qualification.models import fields

from .contract import ASSIGNMENT, CASES, ORDER, PERIOD, WAIT, WINDOW, vector

ROW = set(
    "tick sensor velocity job issued applied physics drive woke latched prepared integrated selected".split()
)
SLOT = set("sent reply received validated ack free ready".split())
REPLY = set("tick key entry returned cpu sent torque accept release".split())


def monotone(*times):
    require(all(type(t) is int and t >= 0 for t in times), "invalid nanosecond timestamp")
    require(all(x <= y for x, y in zip(times, times[1:], strict=False)), "reversed timestamp")


def _check_exchange(slot, header, prepared):
    fields(slot, SLOT)
    reply = fields(slot["reply"], REPLY)
    same([reply["key"], reply["tick"]], [digest(header), header["tick"]], "job binding mismatch")
    monotone(
        prepared,
        slot["sent"],
        reply["entry"],
        reply["returned"],
        reply["sent"],
        slot["received"],
        slot["validated"],
        slot["ack"],
        slot["free"],
        slot["ready"],
    )
    monotone(reply["cpu"])
    if header["hold"] == "before":
        require(reply["sent"] >= header["target"] + WAIT, "shortened forward delay")
    elif header["hold"] == "after":
        require(slot["free"] >= header["target"] + WAIT, "shortened return delay")
    require(type(reply["accept"]) is bool and type(reply["release"]) is bool, "invalid flag")
    require(not reply["release"] or reply["accept"], "refused release")
    vector(reply["torque"])
    return reply


def audit(result, plan, index, *, order=ORDER, assignment=ASSIGNMENT):
    fields(result, {"spec", "initial", "origin", "events", "trace", "worker_cpu", "total_ns"})
    case = order[index]
    spec = {**assignment, "case": case, "trial": index, "plan": digest(plan)}
    same(spec, result["spec"], "changed assignment or plan")
    trace = result["trace"]
    verdict = assess(trace, spec)
    rows = result["events"]
    require(len(rows) == verdict["ticks"], "missing releases")
    side, slots = CASES[case]
    origin = result["origin"]
    monotone(origin)
    monotone(result["worker_cpu"])
    monotone(trace["cost"]["total_ns"], result["total_ns"])
    last = vector(result["initial"])
    pending = {"torque": last, "accept": False, "release": False}
    epoch = digest(spec)
    ready = previous = origin
    repeats = refusals = 0
    attached = True
    applied = sha256()
    window, late, busy, veto, driver, overrun, backup_miss, return_only = (
        [],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
    )
    stamps = []
    for tick, row in enumerate(rows):
        fields(row, ROW)
        same(row["tick"], tick, "release index")
        target = origin + tick * PERIOD
        edge = target + PERIOD
        monotone(
            max(target, previous),
            row["woke"],
            row["latched"],
            row["prepared"],
            row["integrated"],
            row["selected"],
        )
        monotone(edge, row["selected"])
        previous = row["selected"]
        pin(row["physics"])
        pin(row["drive"])
        pin(row["sensor"])
        same(row["applied"], digest(pending), "wrong applied command")
        applied.update(pack("<29d", *pending["torque"]))
        attached = attached and not pending["release"]
        same(trace["rows"][tick + 1][5:7], [attached] * 2, "wrong fixture transition")
        velocity = row["velocity"]
        require(
            type(velocity) is list
            and len(velocity) == 29
            and all(type(v) in (int, float) and isfinite(v) for v in velocity),
            "invalid backup input",
        )
        if not tick:
            same([row["sensor"], velocity], [digest(None), [0.0] * 29], "wrong initial packet")
        slot = row["job"]
        if row["integrated"] > edge:
            overrun.append(tick)
        if row["prepared"] > edge:
            backup_miss.append(tick)
        blocked = ready > target
        expired = row["prepared"] > edge
        require((slot is None) == (blocked or expired), "missing job or overlapping worker")
        accepted = False
        if slot is None:
            if expired:
                driver.append(tick)
            if blocked:
                busy.append(tick)
            state = "expired" if expired else "busy"
        else:
            delay = side if tick in WINDOW and tick not in slots else "none"
            header = {
                "epoch": epoch,
                "tick": tick,
                "target": target,
                "hold": delay,
                "last": last,
                "repeats": repeats,
                "observation": row["sensor"],
            }
            reply = _check_exchange(slot, header, row["prepared"])
            ready = slot["ready"]
            stamps.append(
                {
                    "tick": tick,
                    "policy": reply["returned"] - reply["entry"],
                    "thread_cpu": reply["cpu"],
                    "dispatch": slot["sent"] - target,
                    "validation": slot["validated"] - target,
                    "ack": slot["ack"] - target,
                    "availability": ready - target,
                    "hold": delay,
                }
            )
            if slot["validated"] > edge:
                late.append(tick)
                state = "late"
            else:
                if ready > edge:
                    return_only.append(tick)
                accepted = reply["accept"]
                state = "accepted" if accepted else "veto"
                if not accepted:
                    veto.append(tick)
        if tick in WINDOW:
            window.append(state)
        if accepted:
            require(tick > 0, "missing sensor accepted")
            last = reply["torque"]
            pending = {"torque": last, "accept": True, "release": reply["release"]}
            repeats = 0
        else:
            local = [
                max(-limit, min(limit, a - 1.5 * b))
                for a, b, limit in zip(last, velocity, LIMITS, strict=True)
            ]
            pending = {"torque": local, "accept": False, "release": False}
            repeats += 1
            refusals += 1
        same(row["issued"], pending, "wrong admission, fallback or fixture")
        require(repeats < 3 or tick + 1 == len(rows), "continued after exhaustion")
    same(applied.hexdigest(), trace["hashes"]["actions"], "wrong applied history")
    same(
        [trace["cost"][k] for k in ("terminal_repeats", "guard_ticks", "host_misses")],
        [repeats, refusals, len(late)],
        "reported counts differ",
    )
    return {
        "trial": index,
        "case": case,
        "verdict": verdict,
        "window": window,
        "late": late,
        "busy": busy,
        "expired": driver,
        "late_backup": backup_miss,
        "plant_overrun": overrun,
        "veto": veto,
        "validated_while_worker_delayed": return_only,
        "motion": digest([r["physics"] for r in rows[:650]]),
        "suffix": trace["hashes"]["park_to_inspect"],
        "host_ns": result["total_ns"],
        "jobs": stamps,
        "latch_lag_ns": [row["latched"] - origin - i * PERIOD for i, row in enumerate(rows)],
    }

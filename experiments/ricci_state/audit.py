"""Reconstruct disposition, checkpoint, fallback and application without the worker."""

from hashlib import sha256
from math import isfinite
from struct import pack

from nisayon.engine.contact_rules import assess, integer, pin, require, same
from nisayon.engine.io import digest
from nisayon.qualification.models import fields

from ..ricci_timing.audit import ROW, _check_exchange, monotone
from ..ricci_timing.contract import PERIOD, backup, vector


def check_job(log, slot, header, earliest, arm, prior):
    diag, times, feedback = log
    reply = _check_exchange(slot, header, earliest)
    tick = header["tick"]
    target = header["target"]
    if header["hold"] == "before":
        monotone(target + 41_000_000, reply["sent"])
    same(
        [times[k] for k in ("entry", "returned", "cpu", "checked")],
        [reply["entry"], reply["returned"], reply["cpu"], slot["ack"]],
        "inconsistent worker clocks",
    )
    monotone(slot["sent"], times["begin"], times["snapshot"], times["entry"])
    monotone(
        slot["validated"],
        times["generating"],
        times["responding"],
        times["receipt"],
        times["checked"],
        times["treated"],
        slot["free"],
    )
    late = slot["validated"] > target + PERIOD
    decision = "deadline" if late else "eligible" if reply["accept"] else "veto"
    expected = digest(reply)
    if arm in ("B", "C", "D"):
        expected = {
            "key": reply["key"],
            "reply": expected,
            "validated": slot["validated"],
            "decision": decision,
        }
    same(feedback, expected, "incorrect receiver disposition")
    fields(
        diag,
        set(
            "tick before candidate after estimate status iterations residual absolute dynamics reasons".split()
        ),
    )
    same(diag["tick"], tick, "out of order diagnostic")
    pin(diag["estimate"])
    for key in ("before", "candidate", "after"):
        if diag[key] is not None:
            pin(diag[key])
    if prior is not None:
        same(diag["before"], prior["after"], "worker memory discontinuity")
    after = diag["candidate"]
    if late and arm == "C":
        after = diag["before"]
    elif late and arm == "D":
        after = None
    same(diag["after"], after, "wrong numerical treatment")
    require(
        isinstance(diag["status"], str)
        and isinstance(diag["reasons"], list)
        and all(isinstance(r, str) and r for r in diag["reasons"]),
        "invalid diagnostics",
    )
    same(not diag["reasons"], reply["accept"], "guard disagrees with proposal")
    if diag["iterations"] is not None:
        integer(diag["iterations"], 0, 10**8)
    for key in ("residual", "absolute", "dynamics"):
        x = diag[key]
        require(
            x is None or (type(x) in (int, float) and isfinite(x) and x >= 0), "invalid residual"
        )
    if reply["accept"]:
        require(
            diag["residual"] is not None
            and diag["residual"] <= 1
            and diag["dynamics"] is not None
            and diag["dynamics"] <= 1e-3,
            "unqualified proposal",
        )
    return decision


def audit(packet, spec):
    record = packet["record"]
    same(record["spec"], spec, "wrong assignment")
    trace = record["trace"]
    score = assess(trace, spec)
    rows = record["events"]
    same(len(rows), score["ticks"], "missing intervals")
    monotone(record["worker_cpu"], packet["worker_total_ns"])
    monotone(trace["cost"]["total_ns"], record["total_ns"])
    epoch = digest(spec)
    last = vector(record["initial"])
    pending = {"torque": last, "accept": False, "release": False}
    attached = True
    actions = sha256()
    origin = ready = selected = record["origin"]
    previous = None
    jobs = iter(packet["jobs"])
    fallbacks = streak = 0
    lost = {"deadline": [], "expired": [], "driver": [], "veto": []}
    for tick, (row, take) in enumerate(zip(rows, packet["taken"], strict=True)):
        fields(row, ROW)
        target = origin + tick * PERIOD
        edge = target + PERIOD
        monotone(
            max(selected, target),
            row["woke"],
            row["latched"],
            row["prepared"],
            row["integrated"],
            row["selected"],
        )
        selected = row["selected"]
        monotone(edge, selected)
        same(
            [row["tick"], row["applied"]], [tick, digest(pending)], "incorrect delayed application"
        )
        actions.update(pack("<29d", *pending["torque"]))
        attached = attached and not pending["release"]
        same(trace["rows"][tick + 1][5:7], [attached] * 2, "fixture transition")
        for k in ("drive", "sensor", "physics"):
            pin(row[k])
        v = row["velocity"]
        require(
            len(v) == 29 and all(type(x) in (int, float) and isfinite(x) for x in v),
            "invalid velocity",
        )
        if not tick:
            same([row["sensor"], v], [digest(None), [0.0] * 29], "incorrect initial packet")
        slot = row["job"]
        if row["prepared"] > edge:
            require(take is None, "start without fallback")
            state = "driver"
        else:
            monotone(max(ready, row["prepared"]), take)
            state = "expired" if take >= edge else "started"
        require((slot is not None) == (state == "started"), "wrong job calendar")
        if slot is not None:
            header = {
                "epoch": epoch,
                "target": target,
                "tick": tick,
                "observation": row["sensor"],
                "repeats": streak,
                "last": last,
                "hold": "before" if tick in spec["holds"] else "none",
            }
            log = next(jobs, None)
            require(log is not None, "missing diagnostic")
            state = check_job(log, slot, header, take, spec["arm"], previous)
            previous = log[0]
            ready = slot["ready"]
        if state == "eligible":
            last = slot["reply"]["torque"]
            pending = {"torque": last, "accept": True, "release": slot["reply"]["release"]}
            streak = 0
        else:
            lost[state].append(tick)
            pending = {"torque": backup(last, v), "release": False, "accept": False}
            fallbacks += 1
            streak += 1
        same(row["issued"], pending, "wrong command selection")
        require(streak < 3 or tick + 1 == len(rows), "continued past third refusal")
    require(next(jobs, None) is None, "extra worker record")
    same(actions.hexdigest(), trace["hashes"]["actions"], "changed torque history")
    same(
        [trace["cost"][k] for k in ("terminal_repeats", "guard_ticks", "host_misses")],
        [streak, fallbacks, len(lost["deadline"])],
        "refusal counts",
    )
    return score, lost


def follows_plan(spec, ticks, lost):
    return lost["deadline"] == [t for t in spec["holds"] if t < ticks] and sorted(
        lost["expired"] + lost["driver"]
    ) == [t + 1 for t in spec["holds"] if t + 1 < ticks]

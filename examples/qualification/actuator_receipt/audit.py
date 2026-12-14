"""Reconstruct readiness, occupation and the original G1 obligations from evidence."""

from examples.qualification.command_delivery.audit import LIMITS, _audit, _vector
from nisayon.engine.actuator_receipt import Exchange, Receipt, review_receipts
from nisayon.engine.contact_rules import integer, pin, require, same
from nisayon.engine.io import digest
from nisayon.qualification.models import fields

from .plan import DRIFT_PPB, HOLD_NS, PERIOD


def _time(value, lower):
    return integer(value, lower, 2**63 - 1)


def _receipt(request, event, row, last, active, earliest, epoch):
    k = event["tick"]
    fields(row, {"ingress", "job", "ack", "reply"})
    ingress, job, ack = row["ingress"], row["job"], row["ack"]
    start = _time(ingress["start"], earliest)
    sample = None if k == 0 else [10 * k - 2, k * PERIOD - 4_000_000, k * PERIOD]
    velocity = _vector(ingress["velocity"])
    same(
        ingress,
        {
            "start": start,
            "epoch": epoch,
            "tick": k,
            "sensor": event["sensor"],
            "last": last,
            "sample": sample,
            "velocity": velocity,
            "active": active,
        },
        "different release input",
    )
    if not k:
        same(velocity, [0.0] * 29, "startup velocity")
    if event["source"] is None and k:
        same(velocity, event["velocity"], "changed local input")
    fields(ack, {"epoch", "tick", "command", "backup", "prepared", "validated", "respond"})
    same([ack["epoch"], ack["tick"]], [epoch, k], "different receiver job")
    prepared = _time(ack["prepared"], start)
    backup = [
        min(limit, max(-limit, u - 1.5 * v))
        for limit, u, v in zip(LIMITS, last, velocity, strict=True)
    ]
    same(backup, ack["backup"], "wrong fallback")
    if event["source"] is None:
        same(backup, event["torque"], "fallback did not reach latch")
    if not active:
        same(
            [job, ack["validated"], ack["command"], event["duration_ns"]],
            [None] * 4,
            "work during occupancy",
        )
        _time(row["reply"], _time(ack["respond"], prepared))
        return None
    fields(job, {"entry", "return", "sent", "proposal", "key"})
    entry = _time(job["entry"], start)
    end = _time(job["return"], entry + 1)
    same(end - entry, event["policy_ns"], "changed controller time")
    sent = _time(job["sent"], end)
    proposal = fields(job["proposal"], {"header", "torque", "release", "accepted"})
    key = pin(job["key"])
    same(
        [key, ack["command"], proposal["header"]],
        [digest(proposal), key, digest(ingress)],
        "unbound command",
    )
    same(proposal["accepted"], event["proposed"], "different worker decision")
    require(
        type(proposal["release"]) is bool and (proposal["accepted"] or not proposal["release"]),
        "invalid release",
    )
    require(
        all(abs(x) <= limit for x, limit in zip(_vector(proposal["torque"]), LIMITS, strict=True)),
        "proposal out of bounds",
    )
    if not proposal["accepted"]:
        same(proposal["torque"], backup, "bad worker fallback")
    if event["source"] is not None:
        same(
            [proposal["torque"], proposal["release"]],
            [event["torque"], event["release"]],
            "wrong issued bytes",
        )
    validated = _time(ack["validated"], max(sent, prepared))
    response = _time(ack["respond"], validated)
    reply = _time(row["reply"], response)
    if k == request["target"]:
        observed = validated if request["delay"] == "before" else response
        require(observed - start >= HOLD_NS, "declared stall missing")
    return Exchange(epoch, k, key, start, sent, reply, Receipt(epoch, k, key, validated))


def _clocks(jobs, events):
    reference = review_receipts(jobs, PERIOD, shared_clock=True)
    bracket = review_receipts(jobs, PERIOD)
    bounded = review_receipts(jobs, PERIOD, max_drift_ppb=DRIFT_PPB)
    timing = {
        "jobs": len(jobs),
        "reply_late": [],
        "receiver_late": [],
        "policy_disagrees": [],
        "bracket_unknown": [],
        "bounded_unknown": [],
        "exceptions": [],
        "to_validation_ns": 0,
        "to_reply_ns": 0,
        "peak_validation_ns": 0,
    }
    for job, truth, before, after in zip(jobs, reference, bracket, bounded, strict=True):
        k = job.tick
        elapsed = truth.upper_ns
        wait = job.reply_ns - job.release_ns
        timing["to_validation_ns"] += elapsed
        timing["to_reply_ns"] += wait
        timing["peak_validation_ns"] = max(timing["peak_validation_ns"], elapsed)
        require(
            before.lower_ns <= after.lower_ns <= elapsed <= after.upper_ns <= before.upper_ns,
            "clock bounds exclude reference",
        )
        if wait > PERIOD:
            timing["reply_late"].append(k)
            timing["exceptions"].append(
                {
                    "tick": k,
                    "raw_policy_ns": events[k]["policy_ns"],
                    "validated_ns": elapsed,
                    "sender_window_ns": [before.lower_ns, before.upper_ns],
                    "constrained_ns": [after.lower_ns, after.upper_ns],
                }
            )
        if elapsed > PERIOD:
            timing["receiver_late"].append(k)
        if (events[k]["policy_ns"] > PERIOD) != (elapsed > PERIOD):
            timing["policy_disagrees"].append(k)
        if before.status == "unresolved":
            timing["bracket_unknown"].append(k)
        if after.status == "unresolved":
            timing["bounded_unknown"].append(k)
    return timing


def audit(request, result):
    fields(result, {"trial", "rows", "cost"})
    trial, rows, cost = result["trial"], result["rows"], result["cost"]
    fields(cost, {"setup_ns", "wall_ns", "receiver_cpu_ns", "sender", "receiver"})
    require(
        integer(cost["sender"], 1, 2**32) != integer(cost["receiver"], 1, 2**32),
        "no process separation",
    )
    wall = _time(cost["wall_ns"], 1)
    _time(cost["receiver_cpu_ns"], 1)
    total = trial["trace"]["cost"]["total_ns"]
    require(_time(cost["setup_ns"], 1) + total <= wall, "impossible cost")
    events = trial["events"]
    require(
        isinstance(rows, list) and len(events) == len(rows) and 1 <= len(rows) <= 800,
        "incomplete receipt log",
    )
    epoch = digest(request)
    free = earliest = 0
    last = _vector(trial["startup"])
    jobs, decisions, backup_late = [], [], []
    for k, (event, row) in enumerate(zip(events, rows, strict=True)):
        same(event["tick"], k, "release gap")
        start = k * PERIOD
        job = _receipt(request, event, row, last, start >= free, earliest, epoch)
        earliest = row["reply"]
        if row["ack"]["prepared"] - row["ingress"]["start"] > PERIOD:
            backup_late.append(k)
        if job is None:
            decisions.append("busy")
            continue
        measured = request["target"] in (None, k)
        duration = job.reply_ns - job.release_ns if measured else PERIOD
        same(event["duration_ns"], duration, "unpaid sender time")
        free = start + duration
        edge = job.receipt.validated_ns if request["gate"] == "receiver" else job.reply_ns
        decisions.append("ready" if not measured or edge <= job.release_ns + PERIOD else "discard")
        jobs.append(job)
        if event["source"] is not None:
            last = event["torque"]
    require(earliest - rows[0]["ingress"]["start"] <= total, "clock span exceeds trial")
    record = _audit(request, trial, decisions)
    timing = _clocks(jobs, events)
    timing["backup_late"] = backup_late
    timing["needed_backup_late"] = [i for i in backup_late if events[i]["source"] is None]
    timing["sample_age_at_edge_ns"] = 24_000_000 if len(rows) > 1 else None
    timing["max_backup_ns"] = max(row["ack"]["prepared"] - row["ingress"]["start"] for row in rows)
    return {**record, "process": cost, "timing": timing}

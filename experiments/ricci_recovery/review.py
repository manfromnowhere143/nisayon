"""Audit the original receiver, the charged extra work and every state transition."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import digest, write_json

from ..ricci_deadline.review import inspect, records
from ..ricci_state.report import distribution
from ..ricci_timing.audit import monotone
from ..ricci_timing.contract import PERIOD
from ..ricci_timing.loss import history
from . import panel

BASIC = ("built", "converted", "ready", "solved", "checked")
EXTRA = ("prepared", "launch", "returned", "qualified")


def route(policy, log, diag):
    m, first, second = log["marks"], log["first"], log["second"]
    if first is None:
        require(second is None, "rescue without QP")
        return "setup_failure" if m else "no_qp"
    if first["qualified"]:
        return "primary"
    if (
        first["status"] not in ("solved", "solved inaccurate")
        or first["ratio"] is None
        or first["ratio"] <= 1
        or any(k in diag["reasons"] for k in ("missing_sensor", "stale_packet"))
    ):
        return "ineligible"
    if policy == "A":
        return "fallback"
    if m["checked"] > 16_000_000:
        return "expired" if m["checked"] >= PERIOD else "reserve"
    if "failed" in m:
        return "rescue_error"
    if m["launch"] > 17_250_000:
        return "setup_overrun"
    require(second is not None, "missing second solve")
    if policy == "X":
        return "shadow"
    if not second["qualified"]:
        return "rejected"
    return "rescue" if m["qualified"] <= 18_750_000 else "overrun"


def check_job(policy, times, diag, target):
    log = times["qp"]
    m = log["marks"]
    first, second = log["first"], log["second"]
    path = route(policy, log, diag)
    same(path, log["route"], "incorrect recovery decision")
    names = BASIC if first is not None else BASIC[:2] if m else ()
    if path == "rescue_error":
        require(log.get("error") and second is None, "unexplained failure")
        names += tuple(k for k in EXTRA if k in m) + ("failed",)
    elif path == "setup_overrun":
        names += EXTRA[:2]
    elif path in ("rejected", "rescue", "overrun", "shadow"):
        names += EXTRA
    else:
        require(second is None, "unscheduled second solve")
    same(sorted(m), sorted(names), "incorrect stage coverage")
    monotone(times["entry"], *(target + m[k] for k in names), times["returned"])
    for item, pi in ((first, policy == "D"), (second, policy in "CX")):
        if item is None:
            continue
        same(item["status"].startswith("PIQP 0.8.1:"), pi, "wrong solver")
        if item["qualified"]:
            require(
                item["ratio"] <= 1
                and (
                    item["status"].endswith(".PIQP_SOLVED")
                    if pi
                    else item["status"] in ("solved", "solved inaccurate")
                ),
                "unqualified solution",
            )
    selected = second if path == "rescue" else first
    if selected is not None:
        same(
            [diag["status"], diag["iterations"], diag["residual"]],
            [selected["status"], selected["iterations"], selected["ratio"]],
            "wrong returned candidate",
        )
        same("infeasible" not in diag["reasons"], selected["qualified"], "inconsistent guard")
    if path not in ("primary", "rescue", "overrun"):
        same(diag["before"], diag["after"], "unqualified update")
    return path


def details(packet, spec):
    record = packet["record"]
    rows = record["events"]
    raw = history(rows)
    counts = Counter()
    costs = defaultdict(list)
    opportunities = []
    for diag, times, _ in packet["jobs"]:
        t = diag["tick"]
        target = record["origin"] + PERIOD * t
        slot = rows[t]["job"]
        if t in spec["delay"]:
            require(slot["reply"]["sent"] >= target + 22_000_000, "missing reply delay")
        if t in spec["pressure"]:
            require(times["entry"] >= target + 14_000_000, "missing pressure")
        path = check_job(spec["policy"], times, diag, target)
        counts[path] += 1
        log = times["qp"]
        m = log["marks"]
        if "checked" in m:
            stamps = [times["entry"] - target] + [m[k] for k in BASIC]
            for key, a, b in zip(
                ("build", "convert", "setup", "solve", "qualify"),
                stamps[:-1],
                stamps[1:],
                strict=True,
            ):
                costs[key].append(b - a)
            costs["reply_to_validation"].append(slot["validated"] - times["returned"])
        if log["second"] is not None:
            for key, a, b in (
                ("retry_setup", "checked", "launch"),
                ("retry_solve", "launch", "returned"),
                ("retry_check", "returned", "qualified"),
                ("retry", "checked", "qualified"),
            ):
                costs[key].append(m[b] - m[a])
            costs["retry_validation"].append(slot["validated"] - target)
            costs["retry_available"].append(slot["ready"] - target)
        if path in ("primary", "no_qp"):
            continue
        # Compare through the original proposal, before selection or any retry.
        prefix = digest(
            [raw[:t], raw[t][0], raw[t][2:], diag["before"], diag["estimate"], log["first"]]
        )
        chosen = path == "rescue" and rows[t]["issued"]["accept"]
        opportunities.append(
            {
                "tick": t,
                "prefix": prefix,
                "qp": log,
                "validated": slot["validated"] - target,
                "available": slot["ready"] - target,
                "late": slot["validated"] > target + PERIOD,
                "selected": chosen,
                "applied": chosen and t + 1 < len(rows),
                "previous": diag["before"],
                "next": diag["after"],
            }
        )
    return {
        "policy": spec["policy"],
        "routes": dict(counts),
        "opportunities": opportunities,
        "block": spec["block"],
        "timing_ns": {k: distribution(v) for k, v in costs.items()},
    }


def review(folder, index, replay=False):
    rows = []
    for packet, spec in records(folder, index, panel.validate, panel.assignments):
        row = inspect(packet, spec, False)
        row.update(details(packet, spec))
        if replay:
            from .service import replay as reconstruct

            fresh, score, _ = reconstruct(spec, packet)
            same(fresh["initial"], packet["record"]["initial"], "startup changed")
            same(score, row["measured"], "changed task")
        rows.append(row)
    selection = None
    if replay and len(rows) == 4 * len(panel.BLOCKS):
        from .evaluate import decide

        selection = decide(rows)
    return {"index": index, "trials": rows, "decision": selection}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("pin")
    cli.add_argument("out", type=Path)
    cli.add_argument("--replay", action="store_true")
    args = cli.parse_args()
    result = review(args.folder, args.pin, args.replay)
    write_json(args.out, result)
    for r in result["trials"]:
        print(
            r["index"],
            r["policy"],
            r["ticks"],
            r["measured"]["outcome"],
            r["late"],
            r["missed_starts"],
            r["routes"],
        )

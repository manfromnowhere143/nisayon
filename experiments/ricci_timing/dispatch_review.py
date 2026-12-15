"""Reconstruct starts and missed reservations independently from the clock stamps."""

import argparse
import json
from pathlib import Path

from nisayon.engine.contact_review import validate_bindings
from nisayon.engine.contact_rules import assess, integer, pin, require, same
from nisayon.engine.io import digest
from nisayon.qualification.models import fields

from .audit import ROW, _check_exchange, monotone
from .contract import PERIOD, WINDOW, backup, vector
from .dispatch import ARMS, ORDER, bindings
from .pins import TRANSFER
from .review import RECORDS, checked
from .transfer import assignment, engine


def inspect(packet, plan, i):
    case, arm = ORDER[i]
    seed = plan["seeds"][i // 6]
    spec = {**assignment(seed), "case": case, "trial": i, "plan": digest(plan)}
    result = packet["record"]
    same(result["spec"], spec, "wrong dispatch assignment")
    verdict = assess(result["trace"], spec)
    require(len(result["events"]) == verdict["ticks"], "missing intervals")
    ready = last_end = origin = result["origin"]
    epoch = digest(spec)
    last = vector(result["initial"])
    pending = {"torque": last, "accept": False, "release": False}
    count = refusals = 0
    starts, omitted, busy, expired, late, delayed, plant, backups = [], [], [], [], [], [], [], []
    states = []
    for t, (row, taken) in enumerate(zip(result["events"], packet["taken"], strict=True)):
        fields(row, ROW)
        target = origin + t * PERIOD
        edge = target + PERIOD
        same([row["tick"], row["applied"]], [t, digest(pending)], "changed actuation order")
        monotone(
            max(last_end, target),
            row["woke"],
            row["latched"],
            row["prepared"],
            row["integrated"],
            row["selected"],
        )
        monotone(edge, row["selected"])
        last_end = row["selected"]
        for k in ("sensor", "physics", "drive"):
            pin(row[k])
        if row["integrated"] > edge:
            plant.append(t)
        prior = ready
        if row["prepared"] > edge:
            backups.append(t)
            expired.append(t)
            state = "expired"
            require(taken is None, "expired before dispatch")
        elif arm == "pending":
            monotone(max(ready, row["prepared"]), taken)
            if taken >= edge:
                expired.append(t)
                state = "expired"
            else:
                state = "start"
        else:
            require(taken is None, "non-queued dispatch has a dequeue timestamp")
            if ready > target:
                busy.append(t)
                state = "busy"
            elif arm == "protect" and t in (225, 227):
                omitted.append(t)
                state = "omitted"
            else:
                state = "start"
        job = row["job"]
        require((state == "start") == (job is not None), "incorrect dispatch")
        accepted = False
        if job:
            starts.append(t)
            if prior > target:
                delayed.append(t)
            hold = "before" if case == "B" and t in (225, 227, 229, 230) else "none"
            header = {
                "epoch": epoch,
                "tick": t,
                "target": target,
                "hold": hold,
                "last": last,
                "repeats": count,
                "observation": row["sensor"],
            }
            reply = _check_exchange(job, header, max(row["prepared"], prior, taken or 0))
            ready = job["ready"]
            accepted = reply["accept"] and job["validated"] <= edge
            state = "accepted" if accepted else "veto"
            if job["validated"] > edge:
                late.append(t)
                state = "late"
        if accepted:
            last = reply["torque"]
            pending = {"torque": last, "release": reply["release"], "accept": True}
            count = 0
        else:
            count += 1
            refusals += 1
            pending = {"torque": backup(last, row["velocity"]), "release": False, "accept": False}
        same(row["issued"], pending, "incorrect fallback or stale output")
        require(count < 3 or t + 1 == verdict["ticks"], "continued after guard")
        if t in WINDOW:
            states.append(state)
    cost = result["trace"]["cost"]
    same(
        [cost["guard_ticks"], cost["terminal_repeats"], cost["host_misses"]],
        [refusals, count, len(late)],
        "guard counts",
    )
    return {
        "case": case,
        "arm": arm,
        "seed": seed,
        "ticks": verdict["ticks"],
        "outcome": verdict["outcome"],
        "window": states,
        "started": len(starts),
        "omitted": omitted,
        "busy": busy,
        "late": late,
        "pending": delayed,
        "expired": expired,
        "late_backup": backups,
        "plant_overrun": plant,
        "wall_ns": result["total_ns"],
        "combined_cpu_ns": cost["cpu_ns"] + result["worker_cpu"],
        "prefix": digest(
            [
                [r[k] for k in ("issued", "physics", "drive", "sensor")]
                for r in result["events"][:225]
            ]
        ),
        "at_225": None
        if verdict["ticks"] <= 225
        else digest([result["events"][225][k] for k in ("sensor", "applied", "drive", "physics")]),
    }


def verdict(rows):
    counts = {
        case: {
            arm: sum(
                r["case"] == case and r["arm"] == arm and r["outcome"] == "supported" for r in rows
            )
            for arm in ARMS
        }
        for case in ("B", "ordinary")
    }
    matches = []
    for start in range(0, 12, 3):
        group = rows[start : start + 3]
        matches.append(
            len({(r["prefix"], r["at_225"]) for r in group}) == 1 and group[0]["at_225"] is not None
        )
    held = counts["B"]
    return {
        "completed": counts,
        "matched_prefixes": matches,
        "advantage_over_both": all(matches)
        and counts["ordinary"]["protect"] == 2
        and held["protect"] > max(held["eager"], held["pending"]),
    }


def review(folder, expected, *, replay=False):
    frame = checked(folder / "index.json", pin(expected))
    plan = frame["plan"]
    validate_bindings(plan["native"])
    same(
        [plan["sources"], plan["order"], plan["reserved"]],
        [bindings(), ORDER, [226, 228]],
        "design mismatch",
    )
    same(plan["seeds"][0], 11, "wrong first seed")
    seed = integer(plan["seeds"][1], 2**31, 2**32 - 1)
    require(
        seed not in checked(RECORDS / "transfer/index.json", TRANSFER)["plan"]["seeds"],
        "noise reused",
    )
    reports = []
    for i, (key, _) in enumerate(zip(frame["trials"], ORDER, strict=True)):
        packet = checked(folder / f"{i:02}.json.gz", pin(key))
        report = inspect(packet, plan, i)
        if replay:
            execute = engine(report["seed"], None)
            raw = packet["record"]
            execute(raw["spec"], replay=raw)
        reports.append(report)
    monotone(sum(r["wall_ns"] for r in reports), frame["wall_ns"])
    return {
        **verdict(reports),
        "trials": reports,
        "native_replay": replay,
        "wall_ns": frame["wall_ns"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--sha256")
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    if (args.directory is None) != (args.sha256 is None):
        parser.error("provide a directory and a trusted index digest together")
    if args.directory is None:
        from .pins import DISPATCH

        args.directory, args.sha256 = RECORDS / "dispatch", DISPATCH
    print(json.dumps(review(args.directory, args.sha256, replay=args.replay), indent=2))

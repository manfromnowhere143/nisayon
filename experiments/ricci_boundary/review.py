"""Verify a complete panel, including omissions, queue expiry and the applied trajectory."""

import argparse
import json
from hashlib import sha256
from math import isfinite
from pathlib import Path
from struct import pack

from nisayon.engine.contact_review import validate_bindings
from nisayon.engine.contact_rules import assess, integer, pin, require, same
from nisayon.engine.io import digest
from nisayon.qualification.models import fields

from ..ricci_timing.audit import ROW, _check_exchange, monotone
from ..ricci_timing.contract import PERIOD, backup, vector
from ..ricci_timing.review import checked
from ..ricci_timing.transfer import engine
from .bounds import screen
from .protocol import CONDITIONS, HERE, LOAD_SHA, ORDER, RULES, bindings, prior_seeds, treatment

# Independent of the dispatch implementation. The forecast and true service
# must never be substituted for one another in the decision to start.
SLOW = {"A": {226, 227, 229, 230}, "B": {225, 227, 229, 230}, "ordinary": set()}


def check_load(packet, enabled):
    r = packet["record"]
    bg = packet["background"]
    start, end = packet["start"], packet["end"]
    first, last = r["origin"], r["events"][-1]["selected"]
    monotone(start, first, last, end)
    monotone(r["trace"]["cost"]["total_ns"], r["total_ns"], end - start)
    monotone(r["worker_cpu"])
    if not enabled:
        same(bg, None, "unexpected background process")
        return True
    fields(bg, {"start", "end", "cpu", "count", "file"})
    same(bg["file"], LOAD_SHA, "wrong background work")
    monotone(start, bg["start"], first, last, bg["end"], end)
    monotone(1, bg["count"])
    elapsed = bg["end"] - bg["start"]
    monotone(1, bg["cpu"], elapsed + 1_000_000)
    return 2 * bg["cpu"] >= elapsed


def prefix(rows, t):
    if len(rows) <= t:
        return None
    # Include the worker's observation history as well as motion and fallback.
    path = [[r["sensor"], r["applied"], r["physics"], r["drive"]] for r in rows[: t + 1]]
    updates = [[r["job"] is not None, r["issued"]] for r in rows[:t]]
    return digest([path, updates])


def inspect(packet, plan, index):
    fields(packet, {"record", "taken", "background", "start", "end"})
    condition, rule, forecast, load = ORDER[index]
    case, floor, _ = CONDITIONS[condition]
    queued = rule in ("pending", "protect_pending")
    omit = (
        SLOW[forecast]
        if rule == "skip"
        else ({225, 227} if rule in ("protect", "protect_pending") else set())
    )
    r = fields(
        packet["record"], {"spec", "origin", "initial", "trace", "events", "worker_cpu", "total_ns"}
    )
    spec = treatment(plan, index)
    same(spec, r["spec"], "wrong trial")
    trace = r["trace"]
    score = assess(trace, spec)
    rows = r["events"]
    require(len(rows) == score["ticks"] and len(rows) >= 2, "missing intervals")
    adequate = check_load(packet, load)
    epoch = digest(spec)
    last = vector(r["initial"])
    pending = {"torque": last, "accept": False, "release": False}
    origin = previous = ready = r["origin"]
    applied = sha256()
    attached = True
    streak = total = 0
    clocks = {}
    counts = {
        k: []
        for k in ("late", "veto", "busy", "omitted", "expired", "backup_miss", "overrun", "queued")
    }
    states = []
    for t, (row, take) in enumerate(zip(rows, packet["taken"], strict=True)):
        fields(row, ROW)
        release = origin + t * PERIOD
        edge = release + PERIOD
        same([row["tick"], row["applied"]], [t, digest(pending)], "wrong delayed command")
        applied.update(pack("<29d", *pending["torque"]))
        attached = attached and not pending["release"]
        same(trace["rows"][t + 1][5:7], [attached] * 2, "wrong fixture")
        for key in ("physics", "drive", "sensor"):
            pin(row[key])
        v = row["velocity"]
        require(
            isinstance(v, list)
            and len(v) == 29
            and all(type(x) in (float, int) and isfinite(x) for x in v),
            "invalid velocity",
        )
        if t == 0:
            same([v, row["sensor"]], [[0.0] * 29, digest(None)], "wrong initial input")
        monotone(
            max(release, previous),
            row["woke"],
            row["latched"],
            row["prepared"],
            row["integrated"],
            row["selected"],
        )
        monotone(edge, row["selected"])
        previous = row["selected"]
        if row["integrated"] > edge:
            counts["overrun"].append(t)
        if row["prepared"] > edge:
            state = "backup_miss"
        elif t in omit:
            state = "omitted"
        elif queued:
            monotone(max(ready, row["prepared"]), take)
            state = "expired" if take >= edge else "start"
        else:
            state = "busy" if ready > release else "start"
        if not queued or state in ("backup_miss", "omitted"):
            require(take is None, "unexpected dequeue")
        slot = row["job"]
        require((state == "start") == (slot is not None), "calendar disagrees with dispatch")
        if slot is not None:
            if ready > release:
                counts["queued"].append(t)
            held = t in SLOW[case]
            header = {
                "tick": t,
                "epoch": epoch,
                "target": release,
                "last": last,
                "repeats": streak,
                "observation": row["sensor"],
                "hold": "before" if held else "none",
            }
            reply = _check_exchange(slot, header, max(ready, row["prepared"], take or 0))
            if held:
                monotone(release + floor * 1_000_000, reply["sent"])
            ready = slot["ready"]
            state = (
                "late" if slot["validated"] > edge else ("accepted" if reply["accept"] else "veto")
            )
            if 225 <= t <= 232:
                clocks[str(t)] = {k: slot[k] - release for k in ("sent", "validated", "ready")}
                clocks[str(t)]["worker_sent"] = reply["sent"] - release
        if state == "accepted":
            last = reply["torque"]
            pending = {"torque": last, "accept": True, "release": reply["release"]}
            streak = 0
        else:
            counts[state].append(t)
            pending = {"torque": backup(last, v), "accept": False, "release": False}
            streak += 1
            total += 1
        states.append(state)
        same(row["issued"], pending, "admission or backup changed")
        require(streak < 3 or t + 1 == len(rows), "execution after guard")
    same(applied.hexdigest(), trace["hashes"]["actions"], "applied trajectory changed")
    cost = trace["cost"]
    same(
        [cost["guard_ticks"], cost["terminal_repeats"], cost["host_misses"]],
        [total, streak, len(counts["late"])],
        "refusal counts",
    )
    return {
        "index": index,
        "condition": condition,
        "rule": rule,
        "forecast": forecast,
        "load": load,
        "adequate": adequate,
        "ticks": len(rows),
        "end": trace["end"],
        "outcome": score["outcome"],
        "reset": [trace["hashes"]["initial"], rows[1]["sensor"]],
        "incoming_225": prefix(rows, 225),
        "incoming_229": prefix(rows, 229),
        "window": states[225:233],
        "clocks": clocks,
        "events": counts,
        "starts": sum(r["job"] is not None for r in rows),
        "wall_ns": packet["end"] - packet["start"],
        "setup_ns": cost["setup_ns"],
        "worker_ns": r["worker_cpu"],
        "driver_ns": cost["cpu_ns"],
        "background": packet["background"],
    }


def matched(group, tick):
    values = {r[f"incoming_{tick}"] for r in group}
    return len(values) == 1 and None not in values


def complete(r):
    return r["outcome"] == "supported" and r["ticks"] == 800


def decision(rows, native):
    same(
        [[r[k] for k in ("condition", "rule", "forecast", "load")] for r in rows],
        ORDER,
        "unbalanced comparisons",
    )
    by_cell = {cell: r for cell, r in zip(ORDER, rows, strict=True)}
    load_ok = all(r["adequate"] for r in rows)
    totals = {rule: [] for rule in RULES}
    evidence = []
    for load in (0, 1):

        def get(condition, rule="protect", forecast="B", load=load):
            return by_cell[condition, rule, forecast, load]

        group = [r for r in rows if r["load"] == load]
        for rule in RULES:
            totals[rule].append(sum(complete(get(c, rule)) for c in ("B30", "B41", "A41")))
        single, fast, slow, rescue = (
            get("original"),
            get("B30"),
            get("B41"),
            get("B41", "protect_pending"),
        )
        wrong, correct, aligned = get("A41", "skip"), get("A41", "skip", "A"), get("B41", "skip")

        def ready(r):
            if r["window"][3:5] == ["accepted", "late"]:
                return r["clocks"]["229"]["ready"]
            return None

        def beyond(r):
            return ready(r) is not None and ready(r) > 2 * PERIOD

        def forced(r):
            return r["end"] == "guard" and r["ticks"] == 232 and r["window"][5:] == ["busy", "busy"]

        for trial in (single, fast, slow):
            if beyond(trial):
                require(
                    forced(trial) or trial["events"]["backup_miss"] or trial["end"] == "fall",
                    "contradicted immediate return boundary",
                )
        evidence.append(
            {
                "load": load,
                "matched_225": matched(group, 225),
                "ready_229_ns": [ready(r) for r in (single, fast, slow, rescue)],
                "matched_wait": matched((single, fast), 229),
                "wait_recovery": matched((single, fast), 229)
                and beyond(single)
                and forced(single)
                and ready(fast) is not None
                and ready(fast) <= 2 * PERIOD
                and fast["window"][6:7] == ["accepted"]
                and complete(fast),
                "matched_pending": matched((slow, rescue), 229),
                "pending_rescue": matched((slow, rescue), 229)
                and beyond(slow)
                and forced(slow)
                and beyond(rescue)
                and rescue["window"][5:7] == ["expired", "accepted"]
                and complete(rescue),
                "skip_b41": complete(aligned),
                "information": matched((wrong, correct, aligned), 225)
                and wrong["end"] == "guard"
                and wrong["ticks"] == 228
                and wrong["window"][0] == "omitted"
                and correct["window"][0] == "accepted"
                and complete(correct)
                and complete(aligned),
            }
        )
    eligible = native and load_ok
    winners = [
        rule
        for rule in RULES
        if eligible
        and all(x["matched_225"] for x in evidence)
        and all(
            complete(by_cell["clear", rule, "B", load])
            and all(totals[rule][load] > totals[other][load] for other in RULES if other != rule)
            for load in (0, 1)
        )
    ]
    return {
        "measurements": evidence,
        "held_completions": totals,
        "load_ok": load_ok,
        "native_replay": native,
        "dispatch_winners": winners,
        **{
            k: eligible and all(x[k] for x in evidence)
            for k in ("pending_rescue", "information", "wait_recovery")
        },
    }


def review(folder, expected, *, replay=False):
    frame = fields(checked(folder / "index.json", pin(expected)), {"plan", "wall_ns", "trials"})
    plan = fields(frame["plan"], {"id", "seed", "order", "native", "sources"})
    pin(plan["id"])
    seed = integer(plan["seed"], 2**31, 2**32 - 1)
    require(seed not in prior_seeds(), "old sensor draw")
    same([plan["order"], plan["sources"]], [ORDER, bindings()], "design mismatch")
    validate_bindings(plan["native"])
    rows = []
    previous = 0
    for i, (key, _) in enumerate(zip(frame["trials"], ORDER, strict=True)):
        packet = checked(folder / f"{i:02}.json.gz", pin(key))
        row = inspect(packet, plan, i)
        monotone(previous, packet["start"])
        previous = packet["end"]
        if rows:
            same(row["reset"], rows[0]["reset"], "unmatched sensor or initial state")
        if replay:
            execute = engine(seed, None)
            execute(treatment(plan, i), replay=packet["record"])
        rows.append(row)
    monotone(sum(r["wall_ns"] for r in rows), frame["wall_ns"])
    return {
        "seed": seed,
        "wall_ns": frame["wall_ns"],
        "screen": screen(),
        **decision(rows, replay),
        "trials": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--sha256")
    parser.add_argument("--replay", action="store_true")
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    if (args.directory is None) != (args.sha256 is None):
        parser.error("provide the directory and trusted digest together")
    if args.directory is None:
        from .pins import INDEX

        args.directory, args.sha256 = HERE / "evidence", INDEX
    report = review(args.directory, args.sha256, replay=args.replay)
    if not args.full:
        del report["trials"]
    print(json.dumps(report, indent=2))

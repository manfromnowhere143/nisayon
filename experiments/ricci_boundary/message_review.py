"""Recompute the advance message, past-dependent starts and realized service budget."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from struct import pack

from nisayon.engine.contact_review import validate_bindings
from nisayon.engine.contact_rules import assess, integer, pin, require, same
from nisayon.engine.io import digest
from nisayon.qualification.models import fields

from ..ricci_timing.audit import ROW, _check_exchange, monotone
from ..ricci_timing.contract import PERIOD, WINDOW, backup, request, vector
from ..ricci_timing.review import checked
from ..ricci_timing.transfer import engine
from .advice import solve
from .messages import design, envelope, sources, specification
from .protocol import HERE, prior_seeds
from .review import complete, matched, prefix


def inspect(packet, plan, i):
    fields(packet, {"record", "history", "taken"})
    cell = plan["order"][i]
    pair, queue = cell["pair"], cell["queued"]
    table = solve(queue)["messages"][cell["symbol"]]["submit_after"]
    r = fields(
        packet["record"], {"initial", "origin", "spec", "events", "total_ns", "trace", "worker_cpu"}
    )
    spec = specification(plan, i)
    same(r["spec"], spec, "wrong schedule")
    trace = r["trace"]
    result = assess(trace, spec)
    rows = r["events"]
    require(len(rows) == result["ticks"], "truncated record")
    epoch = digest(spec)
    previous = ready = origin = r["origin"]
    last = vector(r["initial"])
    pending = {"torque": last, "accept": False, "release": False}
    history = ""
    costs = []
    applied = sha256()
    streak = total = late = 0
    attached = True
    for t, (row, take) in enumerate(zip(rows, packet["taken"], strict=True)):
        fields(row, ROW)
        target = origin + t * PERIOD
        edge = target + PERIOD
        monotone(
            max(previous, target),
            row["woke"],
            row["latched"],
            row["prepared"],
            row["integrated"],
            row["selected"],
        )
        monotone(edge, row["selected"])
        previous = row["selected"]
        same([row["tick"], row["applied"]], [t, digest(pending)], "changed command delay")
        applied.update(pack("<29d", *pending["torque"]))
        attached = attached and not pending["release"]
        same(trace["rows"][t + 1][5:7], [attached] * 2, "fixture transition")
        for key in ("sensor", "physics", "drive"):
            pin(row[key])
        choice = t not in WINDOW or history in table
        offered = choice and row["prepared"] <= edge
        if queue and offered:
            monotone(max(ready, row["prepared"]), take)
            started = take < edge
        else:
            require(take is None, "queue was unavailable")
            started = offered and ready <= target
        slot = row["job"]
        require((slot is not None) == started, "wrong prefix-dependent start")
        on_time = False
        if started:
            held = t in WINDOW and t not in pair
            header = {
                "tick": t,
                "epoch": epoch,
                "target": target,
                "last": last,
                "repeats": streak,
                "observation": row["sensor"],
                "hold": "before" if held else "none",
            }
            reply = _check_exchange(slot, header, max(row["prepared"], take or 0, ready))
            if held:
                monotone(target + 41_000_000, reply["sent"])
            if 225 <= t <= 231:
                duration = slot["ready"] - (target if held else max(ready, target))
                costs.append(
                    {
                        "tick": t,
                        "slow": held,
                        "ns": duration,
                        "slack_ns": (45_000_000 if held else 15_000_000) - duration,
                    }
                )
            ready = slot["ready"]
            on_time = slot["validated"] <= edge
            late += int(not on_time)
        if t in WINDOW:
            history += "." if not choice else "+" if on_time else "-"
        if on_time and reply["accept"]:
            streak = 0
            last = reply["torque"]
            pending = {"torque": last, "accept": True, "release": reply["release"]}
        else:
            total += 1
            streak += 1
            pending = {"torque": backup(last, row["velocity"]), "accept": False, "release": False}
        same(row["issued"], pending, "bad admission")
        require(streak < 3 or t + 1 == len(rows), "continued past stop")
    same(history, packet["history"], "changed feedback")
    same(applied.hexdigest(), trace["hashes"]["actions"], "changed application")
    cost = trace["cost"]
    same(
        [total, streak, late],
        [cost["guard_ticks"], cost["terminal_repeats"], cost["host_misses"]],
        "wrong guard counts",
    )
    monotone(cost["total_ns"], r["total_ns"])
    monotone(r["worker_cpu"])
    required = {t for t, s in zip(WINDOW, history, strict=False) if s != "."} | {231}
    return {
        **cell,
        "history": history,
        "ticks": len(rows),
        "outcome": result["outcome"],
        "incoming_225": prefix(rows, 225),
        "service": costs,
        "premises": required == {x["tick"] for x in costs}
        and all(x["slack_ns"] >= 0 for x in costs),
        "missed_deadlines": late,
        "wall_ns": r["total_ns"],
        "cpu_ns": r["worker_cpu"] + cost["cpu_ns"],
        "motion": trace["hashes"]["states"],
    }


def review(folder, expected, *, replay=False):
    from .pins import INDEX

    primary = checked(HERE / "evidence/index.json", INDEX)
    frame = fields(checked(folder / "index.json", pin(expected)), {"plan", "trials", "wall_ns"})
    plan = fields(frame["plan"], {"order", "previous", "native", "sources", "seed"})
    seed = integer(plan["seed"], 2**31, 2**32 - 1)
    require(seed not in prior_seeds() | {primary["plan"]["seed"]}, "repeated draw")
    same(
        [plan["order"], plan["sources"], plan["previous"]],
        [design(), sources(), digest(primary["plan"])],
        "design changed",
    )
    validate_bindings(plan["native"])
    results = []
    previous = 0
    for i, (key, cell) in enumerate(zip(frame["trials"], plan["order"], strict=True)):
        packet = checked(folder / f"{i:02}.json.gz", pin(key))
        raw = packet["record"]
        results.append(inspect(packet, plan, i))
        monotone(previous, raw["origin"])
        previous = raw["events"][-1]["selected"]
        if replay:
            execute = engine(seed, None)
            execute.__globals__["request"] = lambda *a, p=cell["pair"]: envelope(request(*a), p)
            execute(specification(plan, i), replay=raw)
    monotone(sum(r["wall_ns"] for r in results), frame["wall_ns"])
    groups = [results[i : i + 2] for i in range(0, len(results), 2)]
    matches = [matched(group, 225) for group in groups]
    meets = all(matches) and all(complete(r) and r["premises"] for r in results)
    return {
        "trials": results,
        "matched": matches,
        "seed": seed,
        "wall_ns": frame["wall_ns"],
        "native_replay": replay,
        "criterion_met": replay and meets,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--sha256")
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    if (args.directory is None) != (args.sha256 is None):
        parser.error("supply both path and trusted index digest")
    if args.directory is None:
        from .pins import MESSAGES

        args.directory, args.sha256 = HERE / "evidence/messages", MESSAGES
    print(json.dumps(review(args.directory, args.sha256, replay=args.replay), indent=2))

"""Measure warning, issue and application separately. Require native replay for selection."""

import argparse
import sys
from pathlib import Path

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import write_json

from ..ricci_deadline.review import inspect, records
from ..ricci_recovery.review import details
from ..ricci_state.report import distribution
from ..ricci_timing.contract import PERIOD
from ..ricci_timing.loss import compare, history
from ..ricci_timing.review import checked
from . import live
from .cases import DATA


def intervals(packet, spec, result):
    record = packet["record"]
    events = record["events"]
    miss = None
    previous = [None] * 4
    costs = []
    by_tick = {}
    for diag, times, _ in packet["jobs"]:
        t = diag["tick"]
        by_tick[t] = diag
        values = times["warning"]
        for old, new in zip(previous, values, strict=True):
            if old is not None:
                same(old, new, "warning history rewritten")
        if (
            t
            and miss is None
            and t - 1 in result["losses"]["deadline"]
            and events[t - 1]["job"]["reply"]["accept"]
        ):
            miss = t - 1
        same(values[0], miss, "unobservable loss")
        for old, new in zip(previous[1:], values[1:], strict=True):
            if old is None and new is not None:
                same(new, t, "backdated signal")
        require(values[2] is None or miss is not None, "action without a known loss")
        require(values[3] is None or values[2] is not None, "effect without request")
        previous = values
        slot = events[t]["job"]
        require(
            0 <= times["warning_ns"] <= slot["reply"]["returned"] - slot["sent"], "bad signal cost"
        )
        costs.append(times["warning_ns"])
    miss, transfer, request, effective = previous
    if spec["rule"] == "original":
        require(request is None, "changed baseline")

    def stages(t):
        if t is None:
            return None
        slot = events[t]["job"]
        target = record["origin"] + t * PERIOD
        return dict(
            tick=t,
            returned=slot["reply"]["returned"] - target,
            validated=slot["validated"] - target,
            available=slot["ready"] - target,
            selected=events[t]["issued"]["accept"],
            applied_age=events[t + 1]["latched"] - target
            if t + 1 < len(events) and events[t]["issued"]["accept"]
            else None,
        )

    row = dict(
        name=spec["name"],
        rule=spec["rule"],
        miss=miss,
        transfer=transfer,
        request=stages(request),
        effective=stages(effective),
        signal_ns=distribution(costs),
    )
    return row, (history(events), by_tick)


def trial(packet, spec, replay):
    result = inspect(packet, spec, False)
    result.update(details(packet, spec))
    signal, state = intervals(packet, spec, result)
    result.update(signal)
    if replay:
        from .runtime import replay as recompute

        record, score, _ = recompute(spec, packet)
        same(record["initial"], packet["record"]["initial"], "startup changed")
        same(score, result["measured"], "different evaluation")
    return result, state


def join(before, after, at):
    if at is None:
        return False
    t = at["tick"]
    (h, left), (k, right) = before, after
    return (
        t in left
        and t in right
        and h[:t] == k[:t]
        and h[t][0] == k[t][0]
        and h[t][2:] == k[t][2:]
        and all(left[t][key] == right[t][key] for key in ("estimate", "before"))
    )


def pairing(block, states):
    base = next(r for r in block if r["rule"] == "original")
    a = states["original"]
    for row in block:
        b = states[row["rule"]]
        diff = compare(a[0], b[0])
        effective = row["effective"]
        hit = bool(
            join(a, b, effective)
            and effective["applied_age"] is not None
            and diff["issued"] == effective["tick"]
            and diff["applied"] == effective["tick"] + 1
        )
        row.update(
            change=diff,
            matched_request=join(a, b, row["request"]),
            matched_application=hit,
            rescued=bool(hit and "fall" in base["measured"]["violations"] and complete(row)),
            false_request=bool(complete(base) and join(a, b, row["request"])),
        )


def complete(row):
    return row["measured"]["outcome"] == "supported"


def collect(folder, pin, protocol, replay):
    trials = []
    states = {}
    for packet, spec in records(folder, pin, protocol.validate, protocol.assignments):
        row, state = trial(packet, spec, replay)
        trials.append(row)
        states[row["rule"]] = state
        if len(trials) % 3 == 0:
            same(len(states), 3, "duplicate rule")
            require(len({r["name"] for r in trials[-3:]}) == 1, "broken block")
            pairing(trials[-3:], states)
            states = {}
        print(
            row["index"],
            row["name"],
            row["rule"],
            row["ticks"],
            row["measured"]["outcome"],
            flush=True,
            file=sys.stderr,
        )
    return trials


def gate(rows):
    _, chosen = live.selection()
    require(len(rows) == 9, "incomplete development")
    groups = [{r["rule"]: r for r in rows[i : i + 3]} for i in range(0, 9, 3)]
    repaired = [g[chosen]["name"] for g in groups[:2] if g[chosen]["rescued"]]
    controls = all(complete(r) for r in rows[-3:])
    preserved = all(
        complete(g[chosen]) or not (complete(g["original"]) or complete(g["immediate"]))
        for g in groups
    )
    gained = any(complete(g[chosen]) and not complete(g["immediate"]) for g in groups)
    avoided = any(
        g["immediate"]["false_request"]
        and g[chosen]["request"] is None
        and g[chosen]["history"] == g["original"]["history"]
        for g in groups
    )
    return dict(
        repaired=repaired,
        controls=controls,
        preserved=preserved,
        gained=gained,
        avoided=avoided,
        proceed=bool(repaired and controls and preserved and (gained or avoided)),
    )


def development(folder, pin, replay):
    rows = collect(folder, pin, live, replay)
    from .pins import COMPARISON

    index = checked(DATA / "comparison/index.json", COMPARISON)
    results = checked(DATA / "comparison/result.json", index["files"]["result.json"])
    source = {(v["name"], v["rule"]): v for v in results["rows"]}
    for r in rows:
        prior = source[r["name"], r["rule"]]
        r["same_fixed_history"] = r["history"] == prior["history"]
    return dict(pin=pin, trials=rows, decision=gate(rows) if replay else None)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("pin")
    cli.add_argument("out", type=Path)
    cli.add_argument("--replay", action="store_true")
    args = cli.parse_args()
    result = development(args.folder, args.pin, args.replay)
    write_json(args.out, result)
    print(result["decision"])

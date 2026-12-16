"""Prospective comparison. Match whole closed-loop histories through the assigned input."""

from collections import Counter
from statistics import median

from nisayon.engine.contact_rules import require, same

from ..ricci_receiver.score import paired, summarize
from ..ricci_timing.contract import PERIOD
from ..ricci_timing.loss import history
from .events import rows, suspend
from .protocol import COUNT, order

HARD = ("wait", "before", "after")


def groups(indices):
    runs = []
    for j in indices:
        if not runs or j != runs[-1][-1] + 1:
            runs.append([])
        runs[-1].append(j)
    return runs


def exposure(p, details):
    spec = p["spec"]
    j = spec["focus"]
    events = p["events"]
    if j >= len(events):
        return False
    name = spec["challenge"]
    target = p["origin"] + j * PERIOD
    r = events[j]
    if name in HARD:
        window = details[j]["hold"]
        return window[0] < target + 42_000_000 <= window[1] and len(events) > j + 1
    if name == "worker":
        return bool(r["job"] and r["job"]["reply"]["sent"] >= target + 22_000_000)
    if name in ("driver", "relay"):
        return r["driver"][1] >= target + 22_000_000
    if name in ("source", "budget"):
        minimum = 15_000_000 if spec["mode"] == "earlier" else 22_000_000
        return r["released"] >= target + minimum
    return True


def outcome(p):
    r = summarize(p)
    details = rows(p)
    spec = p["spec"]
    j = spec["focus"]
    events = p["events"]
    summary = p["measurement"]
    skew = suspend(summary["start"]["stamp"], summary["end"]["stamp"], summary["start"]["ratio"])
    require(skew[1] >= -10_000, "invalid clock offset")
    ok = (
        abs(skew[0]) <= 1_000_000
        and abs(skew[1]) <= 1_000_000
        and not summary["after"]["warning"]
        and summary["after"]["power"] == "AC Power"
    )
    r.update(
        mode=spec["mode"],
        phase=spec["phase"],
        focus_tick=j,
        reached=exposure(p, details),
        intervals=len(events),
        valid=ok,
        continuous_excess=skew,
        qualified=len(events) - len(r["empty"]),
        bursts=groups(r["empty"]),
        cpu_ns=summary["cpu_ns"],
        peak_rss=summary["peak_rss"],
        elapsed_ns=summary["elapsed_ns"],
    )
    return r


def eligible_handoff(p):
    """Only spontaneous first losses with observed current input before D count."""
    details = rows(p)
    for j, r in enumerate(p["events"]):
        if r["choice"] != "none":
            continue
        if not j or not details[j - 1] or p["spec"]["challenge"] != "ordinary":
            return None
        prev = p["events"][j - 1]
        t = details[j - 1]
        edge = p["origin"] + j * PERIOD
        if (
            prev["choice"] == "worker"
            and prev["integrated"] <= edge
            and t["queued"][4] <= edge
            and t["returned"][3] > edge + PERIOD
            and t["returned"][4] - t["returned"][3] <= 50_000
        ):
            return j
        return None
    return None


def compare(left, right):
    a, b = outcome(left), outcome(right)
    j = a["focus_tick"]
    same(
        [a[k] for k in ("session", "block", "challenge", "route", "focus_tick")],
        [b[k] for k in ("session", "block", "challenge", "route", "focus_tick")],
        "unmatched design",
    )
    prefix = paired(history(left["events"]), history(right["events"]), j)
    result = dict(
        phase=a["phase"],
        challenge=a["challenge"],
        block=a["block"],
        route=a["route"],
        trials=[a["trial"], b["trial"]],
        task=int(b["task"]) - int(a["task"]),
        joint=int(b["joint"]) - int(a["joint"]),
        both_reached=a["reached"] and b["reached"],
        valid=a["valid"] and b["valid"],
        changed_slots=a["empty"] != b["empty"],
        handoff=[eligible_handoff(left), eligible_handoff(right)],
        **prefix,
    )
    return [a, b], result


def decide(trials, pairs):
    same([r["trial"] for r in trials], list(range(COUNT)), "missing attempt")
    same(
        [[r["phase"], r["challenge"], r["block"], r["focus_tick"], r["mode"]] for r in trials],
        order(),
        "different plan",
    )
    same([p["trials"] for p in pairs], [[i, i + 1] for i in range(0, COUNT, 2)], "pairing")

    def subset(phase):
        return [p for p in pairs if p["phase"] == phase]

    def valid(p):
        return p["valid"] and p["both_reached"] and p["matched"]

    def win(p):
        return valid(p) and p["joint"] == 1

    observed = subset("observer")
    primary = subset("wait")
    minimal = subset("light")
    witness = any(
        p["joint"]
        or p["task"]
        or p["changed_slots"]
        or p["first"]["issued"] is not None
        or p["length"] is not None
        for p in observed
    )
    # Opening a separate scheduling study needs a replicated, spontaneous,
    # outcome-relevant window on both wait implementations, not a forced stall.
    windows = [
        p["trials"]
        for p in primary
        if valid(p)
        and p["challenge"] == "ordinary"
        and p["handoff"][0] is not None
        and p["handoff"][0] == p["handoff"][1]
    ]
    relative = {}
    for name, items in (("observer", observed), ("wait", primary), ("light", minimal)):
        relative[name] = {}
        for metric in ("cpu_ns", "peak_rss", "elapsed_ns"):
            ratios = [
                (
                    trials[b][metric] / trials[b]["intervals"]
                    if metric != "peak_rss"
                    else trials[b][metric]
                )
                / (
                    trials[a][metric] / trials[a]["intervals"]
                    if metric != "peak_rss"
                    else trials[a][metric]
                )
                for a, b in (p["trials"] for p in items)
            ]
            relative[name][metric] = median(ratios)
    gains = {
        (p["block"], p["challenge"])
        for p in primary
        if win(p) and p["challenge"] in ("ordinary", "worker")
    }
    confirmed = {(p["block"], p["challenge"]) for p in minimal if win(p)} & gains
    guards = dict(
        complete_pairs=all(valid(p) for p in primary + minimal + observed),
        retained=all(min(p["task"], p["joint"]) >= 0 for p in primary + minimal),
        repeated_gain=bool(confirmed),
        cost=all(v <= 1.10 for arm in ("wait", "light") for v in relative[arm].values()),
        source_excluded=all(
            r["focus"] and r["focus"]["choice"] == "none"
            for r in trials
            if r["challenge"] == "source"
        ),
    )
    return dict(
        outcomes=Counter(r["measured"]["outcome"] for r in trials),
        joint=sum(r["joint"] for r in trials),
        instrumentation_disagreement=witness,
        relative=relative,
        guards=guards,
        requires_resolution_test=all(guards.values()),
        separate_receiver_pairs=windows,
        promote=False,
    )

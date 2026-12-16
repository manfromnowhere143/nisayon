"""Recover intervals on a single monotonic epoch. Preserve ambiguity at every bracket."""

from collections import defaultdict

from nisayon.engine.contact_rules import require, same

from ..ricci_timing.audit import monotone
from ..ricci_timing.contract import PERIOD
from .trace import CAPACITY, LANES


# Record = job, event, argument, host before, host after, CPU, continuous ticks.
def offset(sample, ratio):
    a, b, _, raw = sample
    num, den = ratio
    ns = raw * num // den
    monotone(a, b)
    return ns - b, ns - a


def suspend(first, last, ratio):
    a, b = offset(first, ratio)
    c, d = offset(last, ratio)
    return c - b, d - a


def crossing(previous, deadline):
    for field in ("integrated", "sealed", "selected"):
        if previous[field] > deadline:
            return field
    return "later"


def decompose(r, edge):
    i, s = r["integrated"], r["sealed"]
    monotone(max(i, edge), s, r["selected"])
    return dict(
        raw=s - i,
        scheduled=max(edge - i, 0),
        excess=s - max(edge, i),
        seal_lag=s - edge,
        selection_lag=r["selected"] - s,
    )


def grouped(packet, role):
    lane = packet["observer"]["lanes"][role]
    same(lane["pid"], packet["processes"][0], "foreign thread")
    same(lane["limit"], CAPACITY, "wrong buffer")
    require(lane["dropped"] == 0 and len(lane["events"]) <= CAPACITY, "lossy buffer")
    groups = defaultdict(list)
    previous = cpu = continuous = 0
    for e in lane["events"]:
        j, _, _, a, b, cpu2, t = e
        require(type(j) is int and 0 <= j < len(packet["events"]), "unknown tick")
        monotone(previous, a, b)
        monotone(cpu, cpu2)
        monotone(continuous, t)
        previous, cpu, continuous = b, cpu2, t
        groups[j].append(e)
    return groups


class Sequence:
    def __init__(self, events):
        self.events = iter(events)
        self.current = next(self.events, None)

    def is_next(self, name):
        return self.current is not None and self.current[1] == name

    def take(self, name, arg=None):
        require(self.is_next(name), "missing or disordered " + name)
        e = self.current
        if arg is not None:
            same(e[2], arg, "wrong " + name + " argument")
        self.current = next(self.events, None)
        return e

    def end(self):
        require(self.current is None, "unexpected extra stamp")


def lock(seq, t):
    request = seq.take("request")
    acquired = seq.take("acquired")
    mark = seq.take("stamp", t)
    out = seq.take("unlocked")
    monotone(acquired[4], t, mark[3])
    return request, acquired, out


def hold(seq, target):
    start = seq.take("hold_in", target)
    end = seq.take("hold_out", target)
    monotone(target, end[3])
    return [start[3], end[3]]


def wait(seq, name, target, steps, barrier=None):
    start = seq.take(name + "_in", target)
    stages = []
    while seq.is_next("sleep_in"):
        a = seq.take("sleep_in")
        require(0 < a[2] <= target - start[3] and len(stages) < steps, "bad staged duration")
        b = seq.take("sleep_out", len(stages))
        stages.append([a, b])
    if len(stages) == steps:
        stages.append([seq.take("final_in", target), seq.take("final_out")])
    window = hold(seq, barrier) if barrier is not None else None
    end = seq.take(name + "_out")
    monotone(target, end[3])
    return start, end, stages, window


def rows(packet):
    """No probes on the reference and light arms. Never impute an unobserved wait."""
    spec = packet["spec"]
    events = packet["events"]
    if spec["mode"] in ("off", "light"):
        require("observer" not in packet, "unplanned instrumentation")
        return [None] * len(events)
    obs = packet["observer"]
    same(sorted(obs["lanes"]), sorted(LANES), "probe coverage")
    same(
        [r["pid"] for r in obs["children"]],
        [packet["driver_pid"], packet["processes"][1]],
        "child identity",
    )
    lanes = [grouped(packet, k) for k in LANES]
    seen = [
        v["thread"] for v in [*obs["children"], *obs["lanes"].values()] if v["thread"] is not None
    ]
    require(
        len(set(seen)) == len(seen) and all(type(x) is int and x > 0 for x in seen), "thread alias"
    )
    result = []
    prior = packet["begin"]
    for j, r in enumerate(events):
        target = packet["origin"] + j * PERIOD
        edge = target + PERIOD
        fault = spec["challenge"] if j == spec["focus"] else None
        seq = Sequence(lanes[0][j])
        rise, awake, release_stages, _ = wait(seq, "release", target, 2)
        deliver = seq.take("delivery_in")
        delivered = seq.take("delivered", 10 * j - 2 if j else -1)
        begin = seq.take("integration_in")
        window = hold(seq, target + 42_000_000) if fault == "before" else None
        capture = seq.take("capture_in", j * 10 + 8)
        ready = seq.take("captured", j * 10 + 8)
        queued = seq.take("queued", j * 10 + 8)
        if fault == "after":
            window = hold(seq, target + 42_000_000)
        done = seq.take("integration_out")
        enter, returned, stages, delayed = wait(
            seq,
            "edge",
            edge,
            1 if spec["mode"] == "short" else 2,
            target + 42_000_000 if fault == "wait" else None,
        )
        req, acquired, release = lock(seq, r["sealed"])
        closed = seq.take("closed")
        seq.end()
        monotone(
            prior,
            rise[3],
            awake[4],
            r["woke"],
            r["latched"],
            deliver[3],
            delivered[4],
            r["sampled"],
            r["queued"],
            begin[3],
            done[4],
            r["integrated"],
            enter[3],
            returned[4],
            req[3],
            acquired[3],
            r["sealed"],
            closed[4],
            r["picked"],
            r["selected"],
        )
        prior = r["selected"]
        for kind, group in zip(LANES[1:], lanes[1:], strict=True):
            slot = r["stored"].get(kind)
            s = Sequence(group[j])
            if slot is not None:
                requested, got, unlocked = lock(s, slot["published"])
                monotone(r["released"] if kind == "backup" else r["job"]["validated"], requested[3])
                if slot["after_close"]:
                    monotone(r["sealed"], got[3])
                else:
                    monotone(slot["published"], acquired[3])
            s.end()
        result.append(
            dict(
                release_stages=release_stages,
                delivery=delivered,
                begin=begin,
                capture=capture,
                ready=ready,
                queued=queued,
                done=done,
                enter=enter,
                returned=returned,
                stages=stages,
                request=req,
                acquired=acquired,
                unlocked=release,
                hold=window or delayed,
            )
        )
    return result

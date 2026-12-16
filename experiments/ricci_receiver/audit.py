"""Read a measured N127 group without importing a simulator or inferring fresh sensors."""

from dataclasses import dataclass
from hashlib import sha256
from math import isfinite
from pathlib import Path
from struct import pack

from nisayon.engine.contact_rules import assess, integer, pin, require, same
from nisayon.engine.io import decode_json, digest
from nisayon.qualification.models import fields

from ..ricci_recovery.review import check_job as check_numerics
from ..ricci_service.protocol import quiet
from ..ricci_service.reader import _assets
from ..ricci_state.audit import check_job
from ..ricci_timing.audit import monotone
from ..ricci_timing.contract import PERIOD, backup, startup, vector
from ..ricci_timing.review import checked
from .protocol import COUNT, assignments

ROW = set(
    """tick woke latched sampled queued key sensor released local source_cpu sending driver
    driver_cpu returned verified offered transport_cpu taken job integrated choice sealed picked
    selected issued applied velocity physics drive stored""".split()
)


def proposal_time(r, earliest):
    entry = r["stored"]["worker"]
    monotone(earliest, entry["published"])
    return entry["published"]


def timing(spec, r, target, previous, stop, drained):
    edge = target + PERIOD
    monotone(
        max(target, previous),
        r["woke"],
        r["latched"],
        r["sampled"],
        r["queued"],
        r["integrated"],
        r["sealed"],
        r["picked"],
        r["selected"],
        stop,
    )
    monotone(edge, r["sealed"])
    monotone(
        r["queued"],
        r["released"],
        r["sending"],
        *r["driver"],
        r["returned"],
        r["verified"],
        r["offered"],
        drained,
    )
    same(len(r["driver"]), 6, "driver clocks")
    tick = r["tick"]
    if spec["driver"] == tick:
        monotone(target + spec["wait_ns"], r["driver"][1])
    if spec["source"] == tick:
        monotone(target + 22_000_000, r["released"])
    for key in ("transport_cpu", "driver_cpu", "source_cpu"):
        integer(r[key], 0, 10**12)
    t = r["stored"]["backup"]["published"]
    if spec["route"] == "inline":
        same(r["local"], None, "unplanned local fallback")
        monotone(r["verified"], t, r["offered"])
    else:
        same(len(r["local"]), 2, "local interval")
        if spec["route"] == "direct":
            monotone(r["released"], *r["local"], t, r["sending"])
        else:
            monotone(r["verified"], *r["local"], t, r["offered"])
    if r["offered"] > edge:
        same(r["taken"], None, "expired handoff")
    else:
        monotone(r["offered"], r["taken"], drained)
    same(r["job"] is not None, r["taken"] is not None and r["taken"] < edge, "worker calendar")


def selection(row, edge, last):
    tick = row["tick"]
    velocity = row["velocity"]
    if tick == 0:
        same([row["sensor"], velocity], [digest(None), None], "seed observation")
        fallback = startup(last)
    else:
        require(
            len(velocity) == 29 and all(type(v) in (int, float) and isfinite(v) for v in velocity),
            "velocity data",
        )
        fallback = startup(backup(last, velocity))
    expected = {"backup": fallback}
    slot = row["job"]
    if slot and slot["reply"]["accept"]:
        reply = slot["reply"]
        expected["worker"] = dict(accept=True, torque=reply["torque"], release=reply["release"])
    same(sorted(row["stored"]), sorted(expected), "unexpected stored candidates")
    eligible = []
    for kind, command in expected.items():
        stamp = fields(row["stored"][kind], {"sha", "published", "after_close"})
        same(stamp["sha"], digest(command), "different port command")
        t = stamp["published"]
        require(type(stamp["after_close"]) is bool, "missing publication order")
        if stamp["after_close"]:
            monotone(row["sealed"], t)
        else:
            monotone(t, row["sealed"])
            if t <= edge:
                eligible.append(kind)
    kind = eligible[-1] if eligible else "none"
    name = "seed" if kind == "backup" and tick == 0 else kind
    same(row["choice"], name, "selection disagrees with port")
    if kind == "none":
        monotone(row["stored"]["backup"]["published"], row["selected"])
    chosen = expected.get(kind, fallback)
    same(chosen, row["issued"], "unexplained simulated continuation")
    return chosen


def inspect(packet, spec):
    """Recompute each release independently of the online port implementation."""
    same(packet["spec"], spec, "wrong assignment")
    epoch = digest(spec)
    origin = packet["origin"]
    trace = packet["trace"]
    score = assess(trace, spec)
    same(score, packet["measured"], "altered task result")
    rows = packet["events"]
    same(len(rows), score["ticks"], "incomplete history")
    same(packet["driver_count"], len(rows), "driver count")
    same(len(packet["processes"]), 2, "worker count")
    require(len({packet["driver_pid"], *packet["processes"]}) == 3, "process roles")
    same(len(packet["sync"]), 5, "missing worker probe")
    for probe in packet["sync"]:
        same(len(probe), 3, "probe")
        monotone(packet["begin"], *probe, origin)
    monotone(packet["begin"], origin, packet["stop"], packet["drained"])
    same(trace["cost"]["total_ns"], packet["stop"] - packet["begin"], "wall scope")
    last = vector(packet["initial"])
    pending = startup(last)
    previous = None
    attached = True
    ready = prior = origin
    prior_offer = origin
    actions = sha256()
    streak = misses = refused = worker_ns = 0
    jobs = iter(packet["jobs"])
    for j, r in enumerate(rows):
        fields(r, ROW)
        target = origin + j * PERIOD
        edge = target + PERIOD
        same(r["tick"], j, "release order")
        timing(spec, r, target, prior, packet["stop"], packet["drained"])
        monotone(prior_offer, r["sending"])
        prior_offer = r["offered"]
        prior = r["selected"]
        for name in ("sensor", "physics", "drive"):
            pin(r[name])
        same(r["applied"], digest(pending), "wrong next latch")
        actions.update(pack("<29d", *pending["torque"]))
        attached = attached and not pending["release"]
        same(trace["rows"][j + 1][5:7], [attached] * 2, "wrong fixture")
        header = dict(
            epoch=epoch,
            tick=j,
            target=target,
            hold="none",
            last=last,
            repeats=streak,
            observation=r["sensor"],
        )
        same(digest(header), r["key"], "wrong command identity")
        if r["taken"] is not None:
            monotone(ready, r["taken"])
        slot = r["job"]
        if slot is not None:
            log = next(jobs, None)
            require(log is not None, "missing worker diagnostic")
            state = check_job(log, slot, header, r["taken"], "A", previous)
            previous, times, _ = log
            check_numerics("A", times, previous, target)
            same(times["warning"][2:], [None, None], "unexpected action")
            if slot["reply"]["accept"]:
                monotone(proposal_time(r, slot["validated"]), times["generating"])
            if j in spec["delay"]:
                monotone(target + 22_000_000, slot["reply"]["sent"])
            ready = slot["ready"]
            monotone(ready, packet["drained"])
            misses += state == "deadline"
            worker_ns += slot["reply"]["cpu"]
        pending = selection(r, edge, last)
        if pending["accept"]:
            last, streak = pending["torque"], 0
        else:
            streak += 1
            refused += 1
        require(streak < 3 or j + 1 == len(rows), "continued after stop")
    require(next(jobs, None) is None, "extra diagnostic")
    same(trace["hashes"]["actions"], actions.hexdigest(), "action history")
    same(
        [trace["cost"][k] for k in ("guard_ticks", "terminal_repeats", "host_misses")],
        [refused, streak, misses],
        "cost counts",
    )
    monotone(worker_ns, packet["worker_total_ns"])
    monotone(sum(r["driver_cpu"] for r in rows), packet["driver_cpu"])
    return score


@dataclass(frozen=True, slots=True)
class Study:
    folder: Path
    index: str
    plan: dict
    specs: tuple
    records: tuple

    @classmethod
    def open(cls, folder, expected):
        folder = Path(folder)
        index = checked(folder / "index.json", pin(expected))
        plan = checked(folder / "plan.json", pin(index["plan"]))
        specs = assignments(plan)
        _assets(plan)
        records = index["trials"]
        fields(index, {"plan", "trials"})
        same(len(records), COUNT, "incomplete enrollment")
        for ext in ("start.json", "done.json", "json.gz"):
            same(
                sorted(p.name for p in folder.glob("*." + ext)),
                [f"{i:02}.{ext}" for i in range(COUNT)],
                "trial coverage",
            )
        require(not list(folder.glob("*.failure.json")), "interrupted study")
        previous = 0
        sessions = {}
        for i, (spec, record) in enumerate(zip(specs, records, strict=True)):
            fields(record, {"start", "packet", "pid", "stop"})
            same(
                decode_json((folder / f"{i:02}.done.json").read_bytes()),
                record,
                "changed completion",
            )
            started = checked(folder / f"{i:02}.start.json", pin(record["start"]))
            fields(started, {"spec", "checks", "free", "pid", "at"})
            integer(record["pid"], 1, 2**31 - 1)
            same(started["spec"], spec, "changed start")
            same(started["pid"], record["pid"], "driver session identity")
            same(
                sessions.setdefault(spec["session"], record["pid"]),
                record["pid"],
                "changed session",
            )
            samples = started["checks"]
            integer(len(samples), 1, 20)
            require(quiet(samples[-1]) and not any(map(quiet, samples[:-1])), "preflight")
            require(started["free"] >= 512 * (1 << 20), "storage")
            monotone(previous, *(s["sample_ns"] for s in samples), started["at"], record["stop"])
            previous = record["stop"]
        same(len(set(sessions.values())), 3, "session independence")
        return cls(folder, expected, plan, tuple(specs), tuple(records))

    def load(self, i):
        i = integer(i, 0, COUNT - 1)
        info, spec = self.records[i], self.specs[i]
        started = checked(self.folder / f"{i:02}.start.json", info["start"])
        p = checked(self.folder / f"{i:02}.json.gz", pin(info["packet"]))
        same(
            [p["processes"][0], p["preflight"], p["free"]],
            [info["pid"], started["checks"], started["free"]],
            "unrelated host sample",
        )
        monotone(started["at"], p["begin"], p["drained"], p["after"]["sample_ns"], info["stop"])
        inspect(p, spec)
        return p

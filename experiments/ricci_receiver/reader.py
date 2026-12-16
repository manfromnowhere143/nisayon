"""Inspect the two receiver candidates, the decision, and the subsequent simulated input."""

from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

from nisayon.engine.contact_rules import integer, require, same
from nisayon.engine.io import digest

from ..ricci_service.attestation import expand
from ..ricci_timing.contract import PERIOD, backup
from ..ricci_timing.loss import history
from ..ricci_timing.review import checked
from .audit import Study
from .protocol import COUNT, DATA
from .replay import witnesses


def candidate_path(packet, tick, *, worker=False):
    """Only stamps along this candidate's actual dependency chain, in host time."""
    events = packet["events"]
    r = events[tick]
    if tick:
        yield "previous_selection", events[tick - 1]["selected"]
    for name in ("woke", "latched", "sampled", "queued", "released"):
        yield name, r[name]
    direct = packet["spec"]["route"] == "direct"
    if direct:
        yield "local_begin", r["local"][0]
        yield "local_end", r["local"][1]
        yield "published", r["stored"]["backup"]["published"]
    if worker or not direct:
        yield "sending", r["sending"]
        for k, t in zip(
            ("header", "reading", "received", "computing", "computed", "reply"),
            r["driver"],
            strict=True,
        ):
            yield "driver_" + k, t
        for name in ("returned", "verified"):
            yield name, r[name]
    if not direct:
        if r["local"]:
            yield "local_begin", r["local"][0]
            yield "local_end", r["local"][1]
        yield "published", r["stored"]["backup"]["published"]
    if not worker:
        return
    yield "offered", r["offered"]
    if r["taken"] is not None:
        yield "taken", r["taken"]
    if slot := r["job"]:
        yield "sent", slot["sent"]
        for k in ("entry", "returned", "sent"):
            yield "worker_" + k, slot["reply"][k]
        yield "reply_received", slot["received"]
        yield "validated", slot["validated"]
        if "worker" in r["stored"]:
            yield "worker_published", r["stored"]["worker"]["published"]


def first_late(packet, tick, *, worker=False):
    edge = packet["origin"] + (tick + 1) * PERIOD
    for k, t in candidate_path(packet, tick, worker=worker):
        # Dispatcher refuses a new start at equality. Publication is inclusive.
        if t > edge or (k == "taken" and t == edge):
            return k
    return None


def worker_status(row, edge):
    slot = row["job"]
    if row["taken"] is None:
        return "not_submitted"
    if not slot:
        return "queue_expired"
    if slot["validated"] > edge:
        return "late_validation"
    if not slot["reply"]["accept"]:
        return "veto"
    return "admitted" if row["choice"] == "worker" else "late_publication"


@dataclass(frozen=True, slots=True)
class Archive:
    """A digest-bound measurement and matching witness from a native reconstruction."""

    study: Study
    witness: dict

    @classmethod
    def open(cls, folder, index, replay, sha):
        study = Study.open(Path(folder), index)
        witness = checked(Path(replay), sha)
        same(witness["sources"], witnesses(), "different reconstruction code")
        same(witness["index"], index, "unrelated reconstruction")
        rows = witness["trials"]
        same([r["trial"] for r in rows], list(range(COUNT)), "replay coverage")
        same([r["packet"] for r in rows], [r["packet"] for r in study.records], "packet identity")
        return cls(study, witness)

    @classmethod
    def published(cls):
        from .pins import INDEX, REPLAY

        return cls.open(DATA / "measured", INDEX, DATA / "replay.json", REPLAY)

    def read(self, i):
        p = self.study.load(i)
        w = self.witness["trials"][i]
        samples = expand(w, self.study.records[i]["packet"], p["measured"])
        same(w["history"], digest(history(p["events"])), "different replay history")
        return p, samples

    def interval(self, i, tick):
        p, samples = self.read(i)
        events = p["events"]
        j = integer(tick, 0, len(events) - 1)
        row = events[j]
        sample = samples[j]
        last = next(
            (e["issued"]["torque"] for e in reversed(events[:j]) if e["issued"]["accept"]),
            p["initial"],
        )
        fallback = last if j == 0 else backup(last, row["velocity"])
        t = p["origin"] + j * PERIOD
        slot = row["job"]
        job = next((log for log in p["jobs"] if log[0]["tick"] == j), None)
        through = next((r["tick"] for r in events[: j + 1] if r["choice"] == "none"), None)
        next_latch = events[j + 1]["latched"] - t if j + 1 < len(events) else None
        clocks = {
            k: row[k] - t
            for k in (
                "woke",
                "sampled",
                "released",
                "sending",
                "returned",
                "verified",
                "offered",
                "integrated",
                "sealed",
                "picked",
                "selected",
            )
        }
        publishers = {k: s["published"] - t for k, s in row["stored"].items()}
        clocks.update(
            driver_read=row["driver"][1] - t,
            driver_received=row["driver"][2] - t,
            deadline=PERIOD,
            next_latch=next_latch,
        )
        if slot:
            clocks.update(
                {k: slot[k] - t for k in ("sent", "received", "validated", "ack", "free", "ready")}
            )
            clocks["entry"] = slot["reply"]["entry"] - t
            clocks["controller_returned"] = slot["reply"]["returned"] - t
        return dict(
            trial=i,
            tick=j,
            route=p["spec"]["route"],
            challenge=p["spec"]["challenge"],
            block=p["spec"]["block"],
            packet=self.study.records[i]["packet"],
            outcome=p["measured"]["outcome"],
            simulated_release_ns=j * PERIOD,
            encoder_stamp=asdict(sample) if sample else None,
            host_since_release_ns=clocks,
            backup_path_ns={k: v - t for k, v in candidate_path(p, j)},
            worker_path_ns={k: v - t for k, v in candidate_path(p, j, worker=True)},
            worker_time_limit_at=first_late(p, j, worker=True),
            first_backup_stamp_past_edge=first_late(p, j),
            publication_ns=publishers,
            worker=worker_status(row, t + PERIOD),
            vetoes=job[0]["reasons"] if job else None,
            worker_proposal=slot["reply"]["torque"] if slot else None,
            backup_nm=fallback,
            choice=row["choice"],
            first_empty_through_tick=through,
            qualified=row["issued"] if row["choice"] != "none" else None,
            simulated_selection=row["issued"],
            simulated_input=events[j - 1]["issued"]["torque"] if j else p["initial"],
            next_simulated_input_nm=row["issued"]["torque"] if next_latch is not None else None,
            measured_motor_torque=None,
        )


def distribution(values):
    ordered = sorted(values)
    n = len(ordered)
    if not n:
        return None
    return dict(
        n=n,
        min=ordered[0],
        p50=ordered[(n - 1) // 2],
        p95=ordered[(95 * n - 1) // 100],
        max=ordered[-1],
    )


def clocks(packet):
    """Descriptive within-service timings. No resampling of control intervals."""
    rows = packet["events"]
    origin = packet["origin"]
    counts = Counter()
    choices = Counter()
    empty = []
    costs = {
        key: []
        for key in (
            "sample",
            "source",
            "transport",
            "driver",
            "backup_compute",
            "backup_ready",
            "controller",
            "validation",
            "availability",
            "pick_lag",
            "latch_lag",
        )
    }
    diagnostics = []
    for j, r in enumerate(rows):
        t = origin + j * PERIOD
        edge = t + PERIOD
        kind = worker_status(r, edge)
        counts[kind] += 1
        choices[r["choice"]] += 1
        a, b = r["local"] or r["driver"][3:5]
        for key, value in (
            ("sample", r["sampled"] - t),
            ("source", r["released"] - t),
            ("transport", r["returned"] - r["sending"]),
            ("driver", r["driver"][-1] - r["driver"][0]),
            ("backup_compute", b - a),
            ("backup_ready", r["stored"]["backup"]["published"] - t),
            ("pick_lag", r["picked"] - edge),
        ):
            costs[key].append(value)
        if slot := r["job"]:
            costs["controller"].append(slot["reply"]["returned"] - slot["reply"]["entry"])
            costs["validation"].append(slot["validated"] - t)
            costs["availability"].append(slot["ready"] - t)
        if j + 1 < len(rows):
            costs["latch_lag"].append(rows[j + 1]["latched"] - edge)
        if r["choice"] == "none":
            stage = first_late(packet, j)
            require(stage is not None, "unexpected missing backup")
            empty.append(
                dict(
                    tick=j,
                    first_past_edge=stage,
                    woke_ns=r["woke"] - t,
                    source_ns=r["released"] - t,
                    backup_ns=r["stored"]["backup"]["published"] - t,
                )
            )
        if kind != "admitted":
            diagnostics.append([j, kind, first_late(packet, j, worker=True)])
    return dict(
        worker=counts,
        choices=choices,
        empty=empty,
        exceptions=diagnostics,
        ns={k: distribution(values) for k, values in costs.items()},
        thread_ns={
            k: sum(r[k] for r in rows) for k in ("source_cpu", "transport_cpu", "driver_cpu")
        },
        preflight_count=len(packet["preflight"]),
        free=packet["free"],
        pre_idle=packet["preflight"][-1]["idle_percent"],
        post_idle=packet["after"]["idle_percent"],
        post_warning=packet["after"]["warning"],
    )

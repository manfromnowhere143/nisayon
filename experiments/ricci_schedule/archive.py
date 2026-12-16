"""Verify assignment and receiver receipts before any interval is exposed."""

from dataclasses import dataclass
from pathlib import Path

from nisayon.engine.contact_rules import integer, pin, require, same
from nisayon.engine.io import decode_json, digest

from ..ricci_receiver.audit import inspect
from ..ricci_service.attestation import expand
from ..ricci_service.reader import _assets
from ..ricci_timing.audit import monotone
from ..ricci_timing.loss import history
from ..ricci_timing.review import checked
from .events import rows
from .protocol import COUNT, DATA, PHASES, assignments, phase_range, quiet


def cost(packet):
    m = packet["measurement"]
    start, end = m["start"], m["end"]
    same(start["pid"], packet["processes"][0], "unrelated cost")
    same(
        [start[k] for k in ("pid", "thread", "ratio")],
        [end[k] for k in ("pid", "thread", "ratio")],
        "clock switched",
    )
    first, last = start["stamp"], end["stamp"]
    monotone(
        first[0],
        first[1],
        packet["begin"],
        packet["stop"],
        packet["drained"],
        last[0],
        last[1],
        m["after"]["sample_ns"],
    )
    monotone(first[2], last[2])
    monotone(first[3], last[3])
    same(m["elapsed_ns"], last[1] - first[0], "elapsed time")
    pre, post = m["usage"]
    same(sum(u["rss"] for u in post), m["peak_rss"], "wrong peak memory statistic")
    total = 0
    for a, b in zip(pre, post, strict=True):
        require(
            all(b[k] >= a[k] >= 0 for k in ("system", "user", "rss", "voluntary", "involuntary")),
            "usage counters reversed",
        )
        total += (b["system"] + b["user"]) - (a["system"] + a["user"])
    same(round(1e9 * total), m["cpu_ns"], "unrelated CPU account")
    if "observer" in packet:
        obs = packet["observer"]
        same(start["thread"], obs["lanes"]["loop"]["thread"], "loop identity")
        for child in obs["children"]:
            same(child["ratio"], start["ratio"], "different clock scale")
            monotone(packet["begin"], *child["stamp"][:2], packet["origin"])


@dataclass(frozen=True, slots=True)
class Study:
    folder: Path
    index: str
    plan: dict
    specs: tuple
    records: tuple

    @classmethod
    def open(cls, folder, sha, *, phase=3):
        folder = Path(folder)
        index = checked(
            folder / ("index.json" if phase == 3 else PHASES[phase][0] + ".json"), pin(sha)
        )
        plan = checked(folder / "plan.json", pin(index["plan"]))
        specs = assignments(plan)
        _assets(plan)
        records = index["trials"]
        n = phase_range(phase)[-1] + 1
        same(len(records), n, "incomplete enrollment")
        for k in range(phase):
            sub = decode_json((folder / (PHASES[k][0] + ".json")).read_bytes())
            same(
                sub,
                dict(plan=index["plan"], trials=records[: phase_range(k)[-1] + 1]),
                "altered phase record",
            )
        if n == COUNT:
            for ext in ("start.json", "done.json", "json.gz"):
                same(
                    sorted(p.name for p in folder.glob("*." + ext)),
                    [f"{i:02}.{ext}" for i in range(n)],
                    "enrollment changed",
                )
            require(not list(folder.glob("*.failure.json")), "interrupted phase")
        last = 0
        for i, record in enumerate(records):
            same(
                decode_json((folder / f"{i:02}.done.json").read_bytes()),
                record,
                "altered completion",
            )
            start = checked(folder / f"{i:02}.start.json", pin(record["start"]))
            same(start["spec"], specs[i], "different initial condition")
            checks = start["checks"]
            integer(len(checks), 1, 45)
            require(quiet(checks[-1]) and not any(map(quiet, checks[:-1])), "preflight")
            require(start["free"] >= 1024 * 2**20, "storage")
            monotone(last, *(s["sample_ns"] for s in checks), start["at"], record["stop"])
            last = record["stop"]
        return cls(folder, sha, plan, tuple(specs[:n]), tuple(records))

    def load(self, i):
        record = self.records[integer(i, 0, len(self.records) - 1)]
        start = checked(self.folder / f"{i:02}.start.json", record["start"])
        packet = checked(self.folder / f"{i:02}.json.gz", pin(record["packet"]))
        inspect(packet, self.specs[i])
        cost(packet)
        monotone(
            start["at"],
            packet["measurement"]["start"]["stamp"][0],
            packet["measurement"]["after"]["sample_ns"],
            record["stop"],
        )
        rows(packet)
        return packet


def attest(study, packet, witness):
    i = packet["spec"]["trial"]
    same(witness["trial"], i, "wrong service")
    same(witness["history"], digest(history(packet["events"])), "different motion")
    return expand(witness, study.records[i]["packet"], packet["measured"])


def published():
    from .pins import INDEX

    return Study.open(DATA / "measured", INDEX)

"""Inspect one actual receiver decision and the path to the following sample."""

from dataclasses import asdict

from nisayon.engine.contact_rules import same

from ..ricci_receiver.reader import Archive
from ..ricci_timing.contract import PERIOD
from ..ricci_timing.review import checked
from .archive import attest, published
from .events import decompose, rows
from .protocol import DATA
from .replay import binding


class Reader(Archive):
    @classmethod
    def published(cls):
        from .pins import REPLAY

        study = published()
        witness = checked(DATA / "replay.json", REPLAY)
        same(witness["index"], study.index, "different reconstruction")
        same(witness["sources"], binding(), "reconstruction code changed")
        same(len(witness["trials"]), len(study.records), "reconstruction count")
        return cls(study, witness)

    def read(self, i):
        p = self.study.load(i)
        return p, attest(self.study, p, self.witness["trials"][i])

    def interval(self, i, tick):
        result = super().interval(i, tick)
        p, samples = self.read(i)
        j = result["tick"]
        target = p["origin"] + j * PERIOD
        event = p["events"][j]
        after = p["events"][j + 1] if j + 1 < len(samples) else None
        observations = rows(p)
        detail = observations[j]
        observer = p.get("observer")
        trace = None
        if observer:
            trace = dict(
                fields=["tick", "event", "arg", "lo", "hi", "cpu_ns", "continuous_ticks"],
                ratio=p["measurement"]["start"]["ratio"],
                children=observer["children"],
                lanes={
                    name: dict(
                        pid=d["pid"],
                        thread=d["thread"],
                        dropped=d["dropped"],
                        events=[e for e in d["events"] if e[0] == j],
                    )
                    for name, d in observer["lanes"].items()
                },
            )
        following = None
        if after:
            following = dict(
                stamp=asdict(samples[j + 1]),
                queued_ns=detail["queued"][3] - target if detail else None,
                retrieved_ns=observations[j + 1]["delivery"][3] - target if detail else None,
                sampled_ns=after["sampled"] - target,
                source_ns=after["released"] - target,
                publishers_ns={k: s["published"] - target for k, s in after["stored"].items()},
                deadline_ns=2 * PERIOD,
                choice=after["choice"],
            )
        return result | dict(
            phase=p["spec"]["phase"],
            mode=p["spec"]["mode"],
            host_origin_ns=target,
            decomposition_ns=decompose(event, target + PERIOD),
            process_ids=dict(
                loop=p["processes"][0], worker=p["processes"][1], driver=p["driver_pid"]
            ),
            raw=trace,
            following=following,
        )

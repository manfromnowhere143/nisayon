"""Test admission calendars at one local, serial, nonpreemptive worker."""

import argparse
import gzip
import secrets
from contextlib import contextmanager
from pathlib import Path
from time import monotonic_ns as now

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import canonical_bytes, digest, file_digest, write_json

from .contract import CASES, PERIOD, WINDOW
from .pace import staged
from .transfer import assignment, engine, sources

ARMS = ("eager", "protect", "pending")
FIRST = [("B", arm) for arm in ARMS] + [("ordinary", arm) for arm in reversed(ARMS)]
ORDER = FIRST + FIRST[::-1]
RESERVED = CASES["B"][1]


def bindings():
    here = Path(__file__).parent
    return sources() | {
        name: file_digest(here / name)
        for name in ("DISPATCH.md", "dispatch.py", "dispatch_review.py")
    }


def withhold(tick):
    return tick in WINDOW and tick not in RESERVED and tick + 1 in RESERVED


class Calendar:
    """Only the executor thread touches the connection during an exchange."""

    def __init__(self, receiver, arm):
        self.link = receiver
        self.arm = arm
        self.initial = receiver.initial
        self.taken = {}
        self.futures = []

    @property
    def worker_cpu(self):
        return self.link.worker_cpu

    def _take(self, job, slot):
        # A prior exchange may still have occupied the worker at release.
        # Any older queued item has already expired by this item's release.
        stamp = now()
        self.taken[job["tick"]] = stamp
        if stamp >= job["target"] + PERIOD:
            return
        self.link.count += 1
        self.link._exchange(job, slot)

    def start(self, job):
        if self.arm != "pending":
            if self.arm == "protect" and withhold(job["tick"]):
                return None
            return self.link.start(job)
        slot = {}
        future = self.link.executor.submit(self._take, job, slot)
        self.link.future = future
        self.futures.append(future)
        return slot

    def select(self, slot, target):
        return self.link.select(slot, target)


def acquire(spec, arm):
    from .channel import connect

    local = engine(spec["condition"]["seed"], staged)
    clocks = []

    @contextmanager
    def connection(epoch):
        with connect(epoch) as receiver:
            calendar = Calendar(receiver, arm)
            clocks.append(calendar)
            yield calendar
            for future in calendar.futures:
                future.result(timeout=12)

    local.__globals__["connect"] = connection
    result, verdict = local(spec, paced=True)
    for row in result["events"]:
        if row["job"] == {}:
            row["job"] = None
    return {
        "taken": [clocks[0].taken.get(t) for t in range(len(result["events"]))],
        "record": result,
    }, verdict


def run(out):
    from examples.qualification.contact_transition import native

    from .pins import TRANSFER
    from .review import RECORDS, checked

    prior = checked(RECORDS / "transfer/index.json", TRANSFER)["plan"]["seeds"]
    out.mkdir(parents=True, exist_ok=False)
    start = now()
    seed = 2**31 + secrets.randbits(31)
    require(seed not in prior, "prior noise reused")
    plan = {
        "id": secrets.token_hex(32),
        "sources": bindings(),
        "native": native.bindings(),
        "order": ORDER,
        "seeds": [11, seed],
        "reserved": RESERVED,
    }
    write_json(out / "plan.json", plan)
    trials = []
    for i, (case, arm) in enumerate(ORDER):
        spec = {**assignment(plan["seeds"][i // 6]), "case": case, "trial": i, "plan": digest(plan)}
        write_json(out / f"{i:02}.start.json", spec)
        try:
            result, verdict = acquire(spec, arm)
            same(bindings(), plan["sources"], "changed acquisition code")
            path = out / f"{i:02}.json.gz"
            with path.open("xb") as stream:
                stream.write(gzip.compress(canonical_bytes(result), mtime=0))
            trials.append(file_digest(path))
            print(i, case, arm, verdict["outcome"], verdict["ticks"], flush=True)
        except Exception as exc:
            write_json(
                out / f"{i:02}.failure.json",
                {"failure": type(exc).__name__, "wall_ns": now() - start},
            )
            raise
    write_json(out / "index.json", {"plan": plan, "trials": trials, "wall_ns": now() - start})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    run(parser.parse_args().directory)

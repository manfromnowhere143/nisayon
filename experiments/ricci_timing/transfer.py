"""Fresh sensor noise on the same local runtime. No reserved conditions."""

import argparse
import gzip
import secrets
from pathlib import Path
from time import monotonic_ns, thread_time_ns

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import canonical_bytes, digest, file_digest, write_json

from .contract import ASSIGNMENT
from .pace import bindings, driver, staged
from .pace_review import INDEX, compare
from .review import RECORDS
from .wake import mach_backend

METHODS = ("select", "mach", "staged")
ORDER = tuple(METHODS[(i + j) % 3] for i in range(3) for j in range(3))
HERE = Path(__file__).parent


def sources():
    return bindings() | {
        name: file_digest(HERE / name)
        for name in (
            "TRANSFER.md",
            "audit.py",
            "transfer.py",
            "review.py",
            "pace_review.py",
            "transfer_review.py",
        )
    }


def assignment(seed):
    return {**ASSIGNMENT, "condition": {**ASSIGNMENT["condition"], "seed": seed}}


def engine(seed, wait):
    from ricci_brain.sensing import SensorConfig, Transducers

    from .plant import Plant

    class SensorReset(Plant):
        def __init__(self, initial):
            super().__init__(initial)
            require(not self.queue and not self.states, "seed cannot change during a run")
            self.stream = Transducers(SensorConfig(), seed)

        def observation(self, tick):
            packet = super().observation(tick)
            if tick:
                same(
                    [
                        packet["tick"],
                        round(packet["acquired_s"] * 1e9),
                        round(packet["delivered_s"] * 1e9),
                    ],
                    [10 * tick - 2, 20_000_000 * tick - 4_000_000, 20_000_000 * tick],
                    "changed sensor age",
                )
            return packet

    local = driver(wait)
    # driver() makes a private instance. Never change the original module namespace.
    local.__globals__["Plant"] = SensorReset
    return local


def run(out):
    from examples.qualification.contact_transition import native

    from .worker import wait_until

    screening = compare(RECORDS / "waits", INDEX)
    require(
        "staged" in screening["lower_median_and_p99_with_completion"], "initial comparison failed"
    )
    out.mkdir(parents=True, exist_ok=False)
    start = monotonic_ns()
    absolute, scale = mach_backend()
    waits = {"select": wait_until, "mach": absolute, "staged": staged}
    seeds = [2**31 + secrets.randbits(31) for _ in range(3)]
    require(len(set(seeds)) == 3, "duplicate random reset")
    plan = {
        "id": secrets.token_hex(32),
        "sources": sources(),
        "native": native.bindings(),
        "screen": INDEX,
        "order": ORDER,
        "scale": scale,
        "seeds": seeds,
    }
    write_json(out / "plan.json", plan)
    trials = []
    for i, method in enumerate(ORDER):
        seed = seeds[i // 3]
        spec = {**assignment(seed), "trial": i, "case": "ordinary", "plan": digest(plan)}
        write_json(out / f"{i}.start.json", spec)
        try:
            execute = engine(seed, waits[method])
            cpu = thread_time_ns()
            record, verdict = execute(spec, paced=True)
            cpu = thread_time_ns() - cpu
            same(sources(), plan["sources"], "implementation changed")
            dest = out / f"{i}.json.gz"
            with dest.open("xb") as stream:
                stream.write(gzip.compress(canonical_bytes(record), mtime=0))
            trials.append({"sha256": file_digest(dest), "driver_cpu_ns": cpu})
            print(i, method, verdict["outcome"], verdict["ticks"], flush=True)
        except Exception as exc:
            write_json(
                out / f"{i}.failure.json",
                {"error": type(exc).__name__, "elapsed_ns": monotonic_ns() - start},
            )
            raise
    write_json(
        out / "index.json", {"plan": plan, "trials": trials, "wall_ns": monotonic_ns() - start}
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    run(parser.parse_args().directory)

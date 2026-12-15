"""Run the prospectively ordered wait comparison in a disposable Python process."""

import argparse
import gzip
import secrets
from pathlib import Path
from time import monotonic_ns, sleep, thread_time_ns
from types import FunctionType

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import canonical_bytes, digest, file_digest, write_json

from .contract import ASSIGNMENT, sources
from .wake import mach_backend

ORDER = ("select", "mach", "staged", "staged", "mach", "select")
HERE = Path(__file__).parent


def bindings():
    return sources() | {
        name: file_digest(HERE / name) for name in ("WAKE.md", "PACE.md", "wake.py", "pace.py")
    }


def staged(target):
    """Bound the two preliminary sleeps, then use the original absolute edge."""
    from .worker import wait_until

    for _ in range(2):
        left = target - monotonic_ns()
        if left <= 0:
            return
        sleep(0.75 * left / 1e9)
    wait_until(target)


def driver(until):
    # The original acquisition and its content identity must remain replayable.
    # Bind a single wait function on a local copy. The worker process never sees it.
    from .run import execute

    require(
        not execute.__closure__ and "wait_until" in execute.__code__.co_names,
        "unrecognized acquisition",
    )
    local = FunctionType(
        execute.__code__,
        {**execute.__globals__, "wait_until": until},
        execute.__name__,
        execute.__defaults__,
    )
    local.__kwdefaults__ = execute.__kwdefaults__
    return local


def run(out):
    from examples.qualification.contact_transition import native

    from .worker import wait_until

    out.mkdir(parents=True, exist_ok=False)
    start = monotonic_ns()
    absolute, scale = mach_backend()
    waits = {"mach": absolute, "staged": staged, "select": wait_until}
    plan = {
        "id": secrets.token_hex(32),
        "order": ORDER,
        "scale": scale,
        "sources": bindings(),
        "native": native.bindings(),
    }
    write_json(out / "plan.json", plan)
    trials = []
    for i, method in enumerate(ORDER):
        spec = {**ASSIGNMENT, "case": "ordinary", "trial": i, "plan": digest(plan)}
        write_json(out / f"{i}.start.json", spec)
        execute = driver(waits[method])
        cpu = thread_time_ns()
        try:
            record, verdict = execute(spec, paced=True)
            cpu = thread_time_ns() - cpu
            same(bindings(), plan["sources"], "wait sources changed")
            dest = out / f"{i}.json.gz"
            with dest.open("xb") as stream:
                stream.write(gzip.compress(canonical_bytes(record), mtime=0))
            trials.append({"sha256": file_digest(dest), "driver_cpu_ns": cpu})
            print(i, method, verdict["outcome"], verdict["ticks"], flush=True)
        except Exception as error:
            write_json(
                out / f"{i}.failure.json",
                {"error": type(error).__name__, "elapsed_ns": monotonic_ns() - start},
            )
            raise
    write_json(
        out / "index.json", {"plan": plan, "trials": trials, "wall_ns": monotonic_ns() - start}
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    run(parser.parse_args().directory)

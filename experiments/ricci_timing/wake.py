"""Matched waits on the local host. No scheduling changes or device calls."""

import argparse
import ctypes
import json
import sys
import time
from itertools import permutations
from pathlib import Path
from time import monotonic_ns as now

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import file_digest, write_json

from .contract import PERIOD
from .review import WAKE_PIN, checked, distribution, measured, metadata

HERE = Path(__file__).parent
NAMES = ("select", "sleep", "mach")


def schedule():
    run = measured(metadata(), 0)
    gaps = [
        run["origin"] + (i + 1) * PERIOD - row["integrated"] for i, row in enumerate(run["events"])
    ]
    positive = sorted(t for t in gaps if t > 0)
    require(len(positive) >= 64, "not enough positive waits")
    orders = list(permutations(NAMES))
    draws = [
        (name, positive[((2 * i + 1) * len(positive)) // 128])
        for i in range(64)
        for name in orders[i % 6]
    ]
    return draws + draws[::-1]


def mach_backend():
    require(
        sys.platform == "darwin"
        and time.get_clock_info("monotonic").implementation == "mach_absolute_time()",
        "unsupported shared time base",
    )

    class Scale(ctypes.Structure):
        _fields_ = [("numer", ctypes.c_uint32), ("denom", ctypes.c_uint32)]

    lib = ctypes.CDLL(None)
    info, absolute, wait = lib.mach_timebase_info, lib.mach_absolute_time, lib.mach_wait_until
    info.argtypes = [ctypes.POINTER(Scale)]
    absolute.argtypes = []
    absolute.restype = ctypes.c_uint64
    wait.argtypes = [ctypes.c_uint64]
    scale = Scale()
    require(info(ctypes.byref(scale)) == 0 and scale.numer and scale.denom, "missing clock scale")
    n, d = scale.numer, scale.denom
    for _ in range(32):
        require(now() <= absolute() * n // d <= now(), "Mach epoch mismatch")

    def until(deadline):
        ticks = (deadline * d + n - 1) // n
        require(0 <= ticks < 2**64 and wait(ticks) == 0, "Mach wait failed")

    return until, [n, d]


def sleep_until(deadline):
    remaining = deadline - now()
    if remaining > 0:
        time.sleep(remaining / 1e9)


def identity():
    return {
        "plan": file_digest(HERE / "WAKE.md"),
        "wait": file_digest(Path(__file__)),
        "reference": metadata()["trials"][0],
    }


def acquire(out):
    from .worker import wait_until

    out.mkdir(parents=True, exist_ok=False)
    write_json(out / "start.json", identity())
    mach, scale = mach_backend()
    waits = {"select": wait_until, "sleep": sleep_until, "mach": mach}
    draws = schedule()
    samples = []
    start = now()
    with (out / "samples.jsonl").open("x") as stream:
        for name, ns in draws:
            until = waits[name]
            cpu = time.thread_time_ns()
            target = now() + ns
            until(target)
            end = now()
            cost = time.thread_time_ns() - cpu
            sample = [name, ns, target, end, cost]
            samples.append(sample)
            print(json.dumps(sample), file=stream, flush=True)
            require(end >= target, "early return")
    total = now() - start
    write_json(
        out / "wake.json",
        {"sources": identity(), "samples": samples, "scale": scale, "wall_ns": total},
    )


def compare(packet):
    same(packet["sources"], identity(), "different timing probe")
    values = {n: [] for n in NAMES}
    costs = {n: [] for n in NAMES}
    previous = 0
    for (name, ns), sample in zip(schedule(), packet["samples"], strict=True):
        method, duration, target, end, cpu = sample
        same([method, duration], [name, ns], "different duration or order")
        require(
            all(type(t) is int for t in sample[1:])
            and previous <= target - ns <= target <= end
            and cpu >= 0,
            "invalid wait measurement",
        )
        previous = end
        values[name].append(end - target)
        costs[name].append(cpu)
    return {
        name: {
            "n": len(values[name]),
            "lag_ns": distribution(values[name]),
            "thread_cpu_ns": distribution(costs[name]),
        }
        for name in NAMES
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--acquire", type=Path)
    args = parser.parse_args()
    if args.acquire:
        acquire(args.acquire)
    else:
        print(json.dumps(compare(checked(HERE / "evidence/wake.json", WAKE_PIN)), indent=2))

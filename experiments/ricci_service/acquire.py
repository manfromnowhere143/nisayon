"""Serial acquisition. Freeze once and run each session from a separate process."""

import argparse
import gzip
import os
import re
import secrets
import subprocess
from contextlib import contextmanager
from pathlib import Path
from time import monotonic_ns as clock
from time import sleep

from nisayon.engine.contact_rules import assess, integer, pin, require, same
from nisayon.engine.io import canonical_bytes, decode_json, file_digest, write_json

from ..ricci_timing.review import checked
from ..ricci_warning import live
from ..ricci_warning.cases import capacity
from .protocol import assignments, check_capture, quiet, sources
from .records import HERE


def sample():
    def output(*command):
        return subprocess.check_output(command, text=True, timeout=15)

    power = output("/usr/bin/pmset", "-g", "batt")
    thermal = output("/usr/bin/pmset", "-g", "therm").strip()
    stats = output("/usr/bin/top", "-l", "2", "-s", "1", "-n", "0", "-stats", "pid")
    idle = re.findall(r"([\d.]+)% idle", stats)
    require(len(idle) == 2, "unavailable idle sample")
    # Keep system metrics only. Do not retain device identifiers, process lists or arguments.
    return dict(
        idle_percent=float(idle[-1]),
        load=os.getloadavg(),
        sample_ns=clock(),
        power=power.split("'")[1],
        battery_percent=int(re.search(r"(\d+)%", power)[1]),
        warning=any(
            "warning" in line.lower() and "no " not in line.lower() for line in thermal.splitlines()
        ),
        thermal=thermal.splitlines(),
    )


def measure(spec):
    from ..ricci_recovery import service
    from ..ricci_state import trial
    from ..ricci_timing.contract import backup
    from ..ricci_warning import runtime

    if not spec["instrument_backup"]:
        return runtime.live(spec) | {"backup_bounds": None}

    bounds = []

    def timed(last, velocity):
        start = clock()
        result = backup(last, velocity)
        bounds.append((start, clock()))
        return result

    # Only this private run's driver sees the two extra reads. Keep the original worker.
    run = trial.simulation(spec)
    connect = contextmanager(runtime.local(service.connect.__wrapped__, Popen=runtime.process))
    packet = {"jobs": [], "spans": [], "probes": []}
    require(run.__globals__["backup"] is backup, "unexpected driver")
    run.__globals__.update(backup=timed, connect=lambda epoch: connect(epoch, spec, packet))
    record, _ = run(spec, paced=True)
    for row in record["events"]:
        if row["job"] == {}:
            row["job"] = None
    packet["taken"] = [packet["taken"].get(j) for j in range(len(record["events"]))]
    return dict(record=record, backup_bounds=bounds, **packet)


def freeze(folder):
    require(
        all(
            os.environ.get(n) == "1"
            for n in ("OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OMP_NUM_THREADS")
        ),
        "thread limits",
    )
    plan = live.common(sources) | dict(
        first_hold=bool(secrets.randbits(1)),
        first_trace=bool(secrets.randbits(1)),
        history=file_digest(HERE / "evidence/replay.json"),
    )
    assignments(plan)
    folder.mkdir(parents=True)
    path = folder / "plan.json"
    write_json(path, plan)
    print(file_digest(path))


def session(folder, index, plan_sha):
    plan = checked(folder / "plan.json", pin(plan_sha))
    specs = assignments(plan)
    integer(index, 0, 3)
    import piqp

    from examples.qualification.contact_transition.native import bindings

    same(bindings(), plan["native"], "changed host")
    same(piqp.__version__, plan["piqp"], "changed library")
    require(
        all(
            os.environ.get(n) == "1"
            for n in ("OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OMP_NUM_THREADS")
        ),
        "thread limits",
    )
    earlier = []
    for i in range(index * 2):
        saved = decode_json((folder / f"{i:02}.done.json").read_bytes())
        same(saved["sha"], file_digest(folder / f"{i:02}.json.gz"), "changed earlier attempt")
        earlier.append(saved)
    require(all(x["pid"] != os.getpid() for x in earlier), "reused driver")
    for i in (2 * index, 2 * index + 1):
        spec = specs[i]
        capacity(folder, 192)
        samples = []
        for _ in range(20):
            samples.append(sample())
            if quiet(samples[-1]):
                break
            sleep(3)
        write_json(folder / f"{i:02}.host.json", samples)
        require(quiet(samples[-1]), "no quiet preflight")
        start = clock()
        write_json(folder / f"{i:02}.start.json", spec)
        try:
            packet = measure(spec)
            packet.update(preflight=samples, session_pid=os.getpid(), after=sample())
            path = folder / f"{i:02}.json.gz"
            with path.open("xb") as stream:
                stream.write(gzip.compress(canonical_bytes(packet), compresslevel=6, mtime=0))
            check_capture(packet, spec)
            same(sources(), plan["sources"], "changed acquisition source")
            result = assess(packet["record"]["trace"], spec)
            done = dict(pid=os.getpid(), start=start, stop=clock(), sha=file_digest(path))
            write_json(folder / f"{i:02}.done.json", done)
            earlier.append(done)
            print(i, result["outcome"], result["ticks"], flush=True)
        except BaseException as exc:
            write_json(
                folder / f"{i:02}.failure.json", dict(error=type(exc).__name__, ns=clock() - start)
            )
            raise
    if index == 3:
        path = folder / "index.json"
        write_json(
            path,
            dict(
                plan=plan,
                trials=[r["sha"] for r in earlier],
                elapsed_ns=earlier[-1]["stop"] - earlier[0]["start"],
            ),
        )
        print(file_digest(path))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--session", type=int)
    p.add_argument("--plan-sha")
    args = p.parse_args()
    if args.session is None:
        freeze(args.out)
    else:
        session(args.out, args.session, args.plan_sha)

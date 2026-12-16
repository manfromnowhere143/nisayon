"""Measure on AC power in one fresh process per service. Never replace a start."""

import argparse
import gzip
import os
import resource
import subprocess
import sys
from pathlib import Path
from time import monotonic_ns as now
from time import sleep, time_ns

from nisayon.engine.contact_rules import pin, require, same
from nisayon.engine.io import canonical_bytes, decode_json, file_digest, write_json

from ..ricci_service.acquire import sample
from ..ricci_timing.review import checked
from ..ricci_warning.cases import capacity
from .protocol import COUNT, PHASES, assignments, freeze, phase_range, quiet, sources
from .trace import Clocks


def resources():
    def one(kind):
        r = resource.getrusage(kind)
        return dict(
            user=r.ru_utime,
            system=r.ru_stime,
            rss=r.ru_maxrss,
            voluntary=r.ru_nvcsw,
            involuntary=r.ru_nivcsw,
        )

    return [one(k) for k in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)]


def one(folder, plan, i):
    from importlib.metadata import version

    from examples.qualification.contact_transition.native import bindings

    from ..ricci_receiver.audit import inspect
    from .design import measure
    from .rules import outcome

    spec = assignments(plan)[i]
    same(bindings(), plan["native"], "different native environment")
    same(version("piqp"), plan["piqp"], "solver changed")
    clock = Clocks()
    pre = resources()
    first = clock.identity()
    begin = time_ns()
    packet = measure(spec, clock)
    stop = time_ns()
    last = clock.identity()
    post = resources()
    d = dict(
        start=first,
        end=last,
        utc_ns=[begin, stop],
        usage=[pre, post],
        after=sample(),
        elapsed_ns=last["stamp"][1] - first["stamp"][0],
        peak_rss=[r["rss"] for r in post],
        cpu_ns=round(
            1e9
            * sum(
                (b["system"] + b["user"]) - (a["system"] + a["user"])
                for a, b in zip(pre, post, strict=True)
            )
        ),
    )
    d["peak_rss"] = sum(d["peak_rss"])
    packet["measurement"] = d
    with (folder / f"{i:02}.json.gz").open("xb") as f:
        f.write(gzip.compress(canonical_bytes(packet), compresslevel=5, mtime=0))
    inspect(packet, spec)
    result = outcome(packet)
    print(
        i,
        spec["phase"],
        spec["challenge"],
        spec["mode"],
        result["measured"]["outcome"],
        result["empty"],
        result["reached"],
        result["valid"],
        flush=True,
    )


def collect(folder, plan, phase, sha):
    ids = phase_range(phase)
    records = []
    require(not list(folder.glob("*.failure.json")), "interrupted group")
    for i in range(ids[0]):
        prev = decode_json((folder / f"{i:02}.done.json").read_bytes())
        same(prev["packet"], file_digest(folder / f"{i:02}.json.gz"), "changed previous attempt")
        records.append(prev)
    specs = assignments(plan)
    for i in ids:
        spec = specs[i]
        free = capacity(folder, 1024)
        checks = []
        for _ in range(45):
            checks.append(sample())
            if quiet(checks[-1]):
                break
            sleep(3)
        start = folder / f"{i:02}.start.json"
        write_json(start, dict(spec=spec, checks=checks, free=free, utc_ns=time_ns(), at=now()))
        try:
            require(quiet(checks[-1]), "preflight exhausted")
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    __package__ + ".record",
                    str(folder),
                    "--pin",
                    sha,
                    "--one",
                    str(i),
                ],
                check=True,
                timeout=90,
            )
            same(sources(), plan["sources"], "acquisition code changed")
            row = dict(
                start=file_digest(start),
                packet=file_digest(folder / f"{i:02}.json.gz"),
                stop=now(),
                utc_ns=time_ns(),
            )
            write_json(folder / f"{i:02}.done.json", row)
            records.append(row)
        except BaseException as error:
            write_json(folder / f"{i:02}.failure.json", dict(at=now(), reason=type(error).__name__))
            raise
    file = folder / ("index.json" if len(records) == COUNT else PHASES[phase][0] + ".json")
    write_json(file, dict(plan=sha, trials=records))
    print(file_digest(file), flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--pin")
    cli.add_argument("--phase", type=int)
    cli.add_argument("--one", type=int)
    args = cli.parse_args()
    require(
        all(
            os.environ.get(k) == "1"
            for k in ("OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OMP_NUM_THREADS")
        ),
        "thread limits",
    )
    if args.pin is None:
        plan = freeze()
        assignments(plan)
        args.folder.mkdir(parents=True)
        path = args.folder / "plan.json"
        write_json(path, plan)
        print(file_digest(path))
    else:
        plan = checked(args.folder / "plan.json", pin(args.pin))
        if args.one is None:
            collect(args.folder, plan, args.phase, args.pin)
        else:
            require((args.folder / f"{args.one:02}.start.json").exists(), "no enrollment")
            one(args.folder, plan, args.one)

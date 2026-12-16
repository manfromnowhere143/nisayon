"""Freeze then acquire three serial, order-balanced sessions. Never replace an enrollment."""

import argparse
import gzip
import os
from pathlib import Path
from time import monotonic_ns as now
from time import sleep

from nisayon.engine.contact_rules import integer, pin, require, same
from nisayon.engine.io import canonical_bytes, decode_json, file_digest, write_json

from ..ricci_service.acquire import sample
from ..ricci_service.protocol import quiet
from ..ricci_timing.review import checked
from ..ricci_warning.cases import capacity
from .protocol import COUNT, assignments, design, sources


def session(folder, number, expected):
    import piqp

    from examples.qualification.contact_transition.native import bindings

    from .live import measure
    from .score import summarize

    plan = checked(folder / "plan.json", pin(expected))
    specs = assignments(plan)
    same(plan["native"], bindings(), "different machine")
    same(plan["piqp"], piqp.__version__, "different solver")
    start = integer(number, 0, 2) * 15
    previous = []
    for i in range(start):
        row = decode_json((folder / f"{i:02}.done.json").read_bytes())
        same(file_digest(folder / f"{i:02}.json.gz"), row["packet"], "changed earlier trial")
        require(row["pid"] != os.getpid(), "session reused")
        previous.append(row)
    for i in range(start, start + 15):
        spec = specs[i]
        free = capacity(folder, 512)
        same(sources(), plan["sources"], "changed sources")
        checks = []
        for _ in range(20):
            checks.append(sample())
            if quiet(checks[-1]):
                break
            sleep(3)
        start_file = folder / f"{i:02}.start.json"
        write_json(start_file, dict(spec=spec, checks=checks, free=free, pid=os.getpid(), at=now()))
        try:
            require(quiet(checks[-1]), "failed preflight")
            packet = measure(spec)
            packet.update(preflight=checks, after=sample(), free=free)
            out = folder / f"{i:02}.json.gz"
            with out.open("xb") as f:
                f.write(gzip.compress(canonical_bytes(packet), compresslevel=6, mtime=0))
            same(sources(), plan["sources"], "changed in acquisition")
            row = dict(
                start=file_digest(start_file), packet=file_digest(out), pid=os.getpid(), stop=now()
            )
            write_json(folder / f"{i:02}.done.json", row)
            previous.append(row)
            r = summarize(packet)
            print(
                i,
                spec["block"],
                spec["challenge"],
                spec["route"],
                r["measured"]["outcome"],
                r["empty"],
                flush=True,
            )
        except BaseException as exc:
            write_json(folder / f"{i:02}.failure.json", dict(reason=type(exc).__name__, at=now()))
            raise
    if len(previous) == COUNT:
        path = folder / "index.json"
        write_json(path, dict(plan=expected, trials=previous))
        print(file_digest(path), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--session", type=int)
    parser.add_argument("--pin")
    args = parser.parse_args()
    require(
        all(
            os.environ.get(key) == "1"
            for key in ("OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OMP_NUM_THREADS")
        ),
        "thread limits",
    )
    if args.session is None:
        plan = design()
        args.out.mkdir(parents=True)
        file = args.out / "plan.json"
        write_json(file, plan)
        print(file_digest(file))
    else:
        session(args.out, args.session, args.pin)

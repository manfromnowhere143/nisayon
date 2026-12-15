"""Verify the measured diagnostic using the original measured dispatch calendars."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import monotonic_ns, process_time_ns

from nisayon.engine.io import digest, file_digest, write_json

from .pins import INDEX
from .records import HERE, load


def verify(i):
    from dataclasses import asdict

    from .native import reconstruct

    cpu = process_time_ns()
    spec, packet, result, sha, plan = load("N126", i, HERE / "evidence/measured", INDEX)
    samples = reconstruct("N126", spec, packet, result, plan)
    rows = [None if x is None else asdict(x) for x in samples]
    return dict(
        study="N126",
        trial=i,
        packet=sha,
        ticks=len(rows),
        outcome=result["outcome"],
        samples=digest(rows),
    ), process_time_ns() - cpu


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    start = monotonic_ns()
    with ProcessPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(verify, range(8)))
    sources = {
        n: file_digest(HERE / n) for n in ("native.py", "records.py", "protocol.py", "measured.py")
    }
    write_json(
        args.out,
        dict(
            sources=sources,
            trials=[r for r, _ in results],
            wall_ns=monotonic_ns() - start,
            task_cpu_ns=sum(t for _, t in results),
        ),
    )
    print(file_digest(args.out))

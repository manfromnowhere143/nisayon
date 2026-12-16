"""Regenerate plant, observations and controller on the measured dispatch calendar."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import monotonic_ns

from nisayon.engine.io import file_digest, write_json

from ..ricci_receiver.replay import one
from .archive import Study
from .protocol import HERE


def binding():
    return {p: file_digest(HERE / p) for p in ("archive.py", "replay.py")}


def run(folder, sha, path):
    t = monotonic_ns()
    study = Study.open(folder, sha)
    results = []
    cpu = 0
    with ProcessPoolExecutor(max_workers=3) as pool:
        for r, ns in pool.map(one, ((study, i) for i in range(len(study.records)))):
            print(r["trial"], r["outcome"], r["ticks"], flush=True)
            results.append(r)
            cpu += ns
    write_json(
        path,
        dict(
            index=sha,
            sources=binding(),
            trials=results,
            task_cpu_ns=cpu,
            wall_ns=monotonic_ns() - t,
        ),
    )
    print(file_digest(path))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("index")
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    run(args.folder, args.index, args.out)

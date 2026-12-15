"""Recompute retained services. No host timing is measured by this replay."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path
from time import monotonic_ns, process_time_ns

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import digest, file_digest, write_json

from .native import reconstruct
from .records import ARCHIVES, HERE, enrollment, load


def replay_one(item):
    study, index = item
    start = process_time_ns()
    spec, packet, result, sha, plan = load(study, index, *ARCHIVES[study])
    samples = reconstruct(study, spec, packet, result, plan)
    rows = [None if x is None else asdict(x) for x in samples]
    same(rows[0], None, "unexpected startup observation")
    for j, s in enumerate(samples[1:], 1):
        same(
            [s.tick, round(1e9 * s.acquired_s), round(1e9 * s.delivered_s), s.valid],
            [10 * j - 2, 20_000_000 * j - 4_000_000, 20_000_000 * j, [True] * 4],
            "different sensor contract",
        )
    return dict(
        study=study,
        trial=index,
        packet=sha,
        samples=digest(rows),
        ticks=len(rows),
        outcome=result["outcome"],
    ), process_time_ns() - start


def run(path):
    start = monotonic_ns()
    tasks = []
    for name in ("N124", "N125", "N122"):
        _, entries = enrollment(name, *ARCHIVES[name])
        for i, (spec, _) in enumerate(entries):
            tasks.append((spec.get("policy") != "A", name, i))
    ordered = [(n, i) for _, n, i in sorted(tasks)]
    require(len(set(ordered)) == len(ordered) == 91, "enrollment changed")
    rows = []
    cpu = 0
    with ProcessPoolExecutor(max_workers=3) as pool:
        for record, duration in pool.map(replay_one, ordered):
            print(record["study"], record["trial"], record["ticks"], record["outcome"], flush=True)
            rows.append(record)
            cpu += duration
    sources = {n: file_digest(HERE / n) for n in ("native.py", "records.py", "replay.py")}
    write_json(
        path, dict(sources=sources, trials=rows, wall_ns=monotonic_ns() - start, task_cpu_ns=cpu)
    )
    print(file_digest(path))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)

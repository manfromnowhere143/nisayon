"""Retain the complete two-palm sweep with independently replayable assignments."""

import gzip
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

import mujoco
import numpy as np

from nisayon.engine.io import canonical_bytes, digest, file_digest, write_json

from . import pair


def run_panel(directory: Path, gains: str):
    start = perf_counter()
    directory.mkdir(parents=True, exist_ok=False)
    write_json(directory / "assignment.json", [asdict(c) for c in pair.assignments()])
    records = []
    with (directory / "attempts.jsonl").open("xb") as log:
        for case in pair.assignments():
            begin = perf_counter()
            rows, starts = pair.simulate(case, gains)
            with (directory / (digest(asdict(case)) + ".npy")).open("xb") as stream:
                np.save(stream, rows, allow_pickle=False)
            result = pair.score(case, rows, starts)
            records.append(result)
            log.write(canonical_bytes({"wall_s": perf_counter() - begin, **result}) + b"\n")
            log.flush()
    packet = directory / "pair.json.gz"
    with packet.open("xb") as stream:
        stream.write(
            gzip.compress(
                canonical_bytes(
                    {
                        "sources": {
                            name: file_digest(Path(__file__).with_name(name))
                            for name in (
                                "pair.py",
                                "finger.py",
                                "delay.py",
                                "panel.py",
                                "PAIR.md",
                                "DELAY.md",
                            )
                        },
                        "controller": gains,
                        "mujoco": mujoco.__version__,
                        "records": records,
                    }
                ),
                mtime=0,
            )
        )
    cost = {
        "sha256": file_digest(packet),
        "attempts_sha256": file_digest(directory / "attempts.jsonl"),
        "raw_bytes": sum(p.stat().st_size for p in directory.glob("*.npy")),
        "trials": len(records),
        "acquisition_export_wall_s": perf_counter() - start,
    }
    write_json(directory / "cost.json", cost)
    return cost

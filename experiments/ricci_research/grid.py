"""Acquire the complete assigned panel locally and retain every native sample."""

import gzip
import platform
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

import mujoco
import numpy as np

from nisayon.engine.io import canonical_bytes, file_digest, write_json

from .finger import COLUMNS, acquire, assignments

HERE = Path(__file__).resolve().parent


def identity():
    return {
        "format": "ricci.supported-contact.v1",
        "columns": COLUMNS,
        "python": platform.python_version(),
        "mujoco": mujoco.__version__,
        "numpy": np.__version__,
        "machine": platform.machine(),
        "system": platform.system(),
        "sources": {
            name: file_digest(HERE / name)
            for name in ("PLAN.md", "finger.py", "grid.py", "../ricci_brain01/uv.lock")
        },
    }


def run_grid(directory: Path):
    start = perf_counter()
    directory.mkdir(parents=True, exist_ok=False)
    header = identity()
    write_json(directory / "assignment.json", [asdict(c) for c in assignments()])
    records = []
    with (directory / "attempts.jsonl").open("xb") as attempts:
        for case in assignments():
            begin = perf_counter()
            row = acquire(case, directory)
            attempts.write(canonical_bytes({"wall_s": perf_counter() - begin, **row}) + b"\n")
            attempts.flush()
            records.append(row)
    if identity() != header:
        raise ValueError("source changed during acquisition")
    packet = directory / "grid.json.gz"
    with packet.open("xb") as stream:
        stream.write(gzip.compress(canonical_bytes({"header": header, "rows": records}), mtime=0))
    cost = {
        "sha256": file_digest(packet),
        "attempts_sha256": file_digest(directory / "attempts.jsonl"),
        "trials": len(records),
        "raw_bytes": sum(p.stat().st_size for p in directory.glob("*.npy")),
        "acquisition_export_wall_s": perf_counter() - start,
    }
    write_json(directory / "cost.json", cost)
    return cost

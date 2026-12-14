"""Run the fixed, exposed development sequence in all six orders of three writers."""

from __future__ import annotations

import argparse
import itertools
import json
import platform
import resource
import subprocess
import sys
import tarfile
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

import reference
import run
from comparison import clock, elapsed
from reference import check
from review import DEFAULT, PIN, read

from nisayon.engine import slider_native
from nisayon.engine import succession as campaign
from nisayon.engine import succession_review as reader
from nisayon.engine.io import canonical_bytes, file_digest, write_json

MODES = ("full", "call", "session")
HERE = Path(__file__).resolve()


@contextmanager
def count_work():
    """Count entries into the original code objects without replacing the evaluator."""
    monitor = sys.monitoring
    slot = monitor.PROFILER_ID
    targets = {
        f.__code__: f.__name__ for f in (reader._metrics, campaign._receipts, slider_native.execute)
    }
    counts = Counter()

    def started(code, offset):
        counts[targets[code]] += 1

    monitor.use_tool_id(slot, "slider prefix measurement")
    try:
        monitor.register_callback(slot, monitor.events.PY_START, started)
        for code in targets:
            monitor.set_local_events(slot, code, monitor.events.PY_START)
        yield counts
    finally:
        for code in targets:
            monitor.set_local_events(slot, code, 0)
        monitor.register_callback(slot, monitor.events.PY_START, None)
        monitor.free_tool_id(slot)


def inputs():
    index = read(DEFAULT / "index.json", PIN)
    freeze = read(DEFAULT / "freeze.json", index["freeze"])
    fixed = read(DEFAULT / "fixed.json", index["arms"]["fixed"])
    check(file_digest(HERE.with_name("reference.py")) == freeze["files"]["reference.py"], "scorer")
    return freeze, fixed


def measure(root, mode):
    started = clock()
    freeze, fixed = inputs()
    spec = freeze["spec"]
    bindings = slider_native.bindings()
    expected = freeze["bindings"]
    expected["source"]["orchestrator"] = file_digest(Path(campaign.__file__))
    check(bindings == expected, "different native setup")
    path = root / "store"
    known = spec["development_mm_s"] + run.HARNESS + [v for p in spec["smoke"] for v in p]
    archive = root / "fixed.nisayon.zip"
    check(mode in MODES, "writer mode")
    setup = elapsed(started)

    with count_work() as counts:
        began = clock()
        session = campaign.CampaignSession(path) if mode == "session" else None

        def store():
            if mode == "call":
                return campaign.CampaignSession(path)
            return session if session is not None else path

        report = campaign.create_campaign(
            store(), spec["baseline"], panels=spec["fixed"], known_mm_s=known
        )
        create = elapsed(began)
        stages = []
        for i, panel in enumerate(spec["fixed"]):
            start = clock()
            assigned = reference.fixed_configs(spec, i)
            if 0 < i < len(spec["fixed"]) - 1:
                check(report["accepted"] == assigned["parent"], "diverged parent")
            key = campaign.enroll(
                store(),
                assigned["candidate"],
                expected_parent=report["head"],
                expected_checkpoint=report["checkpoint"],
            )
            declare = elapsed(start)
            start = clock()
            if i == 5:
                report = run._missing(store(), key, panel[0])
            else:
                report = campaign.resume(store(), key)
            stages.append({"enroll": declare, "run": elapsed(start)})
        start = clock()
        exported = campaign.export_campaign(
            store(), archive, expected_checkpoint=report["checkpoint"]
        )
        export = elapsed(start)
        start = clock()
        reviewed = reader.review_campaign(
            archive, expected_checkpoint=report["checkpoint"], expected_campaign=report["campaign"]
        )
        check(reviewed == report, "archive readback")
        review = elapsed(start)
        cost = {
            "inclusive": elapsed(began),
            "create": create,
            "stages": stages,
            "export": export,
            "review": review,
        }
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    check(
        canonical_bytes([run.reduce_stage(s) for s in report["stages"]])
        == canonical_bytes(fixed["decisions"]),
        "original fixed measurements",
    )
    write_json(
        root / "receipt.json",
        {
            "mode": mode,
            **exported,
            "setup": setup,
            "cost": cost,
            "calls": dict(counts),
            "accepted": report["accepted"],
            "confirmation": report["confirmation"],
            "max_rss_bytes": peak if sys.platform == "darwin" else peak * 1024,
        },
    )


def main(out):
    out.mkdir(parents=True, exist_ok=False)
    order = list(itertools.permutations(MODES))
    plan = {
        "study": PIN,
        "orders": order,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "driver": file_digest(HERE),
        "writer": file_digest(Path(campaign.__file__)),
        "old_driver": file_digest(HERE.with_name("run.py")),
    }
    write_json(out / "plan.json", plan)
    samples = []
    for block, modes in enumerate(order):
        for mode in modes:
            root = out / "local" / f"{block}-{mode}"
            root.mkdir(parents=True)
            start = clock()
            subprocess.run(
                [sys.executable, str(HERE), str(root), "--worker", mode], check=True, timeout=180
            )
            outer = elapsed(start)
            row = json.loads((root / "receipt.json").read_bytes())
            check(row["mode"] == mode, "worker identity")
            name = f"{root.name}.nisayon.zip"
            samples.append({"block": block, "name": name, "outer": outer, **row})
            print(block, mode, row["calls"], row["cost"]["inclusive"]["wall_ns"] / 1e9, flush=True)
    # Standard, lossless transport. The inner bytes remain ordinary review ZIPs.
    start = clock()
    archive = out / "archives.tar.xz"
    with tarfile.open(archive, "x:xz", preset=5) as tar:
        for row in samples:
            path = out / "local" / f"{row['block']}-{row['mode']}" / "fixed.nisayon.zip"
            check(file_digest(path) == row["bundle_sha256"], "archive changed")
            info = tarfile.TarInfo(row["name"])
            info.size = path.stat().st_size
            with path.open("rb") as f:
                tar.addfile(info, f)
    write_json(
        out / "index.json",
        {
            "plan": file_digest(out / "plan.json"),
            "runs": samples,
            "archives": file_digest(archive),
            "pack": elapsed(start),
        },
    )
    print("index", file_digest(out / "index.json"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--worker", choices=MODES, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        measure(args.folder, args.worker)
    else:
        main(args.folder)

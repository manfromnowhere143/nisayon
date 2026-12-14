"""Interrupt our own acquisition worker during the first native trial. POSIX only."""

import argparse
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from nisayon.engine import contact_transition as engine
from nisayon.engine.contact_rules import ROOT, require, same
from nisayon.engine.declarations import _write_once
from nisayon.engine.io import decode_json

from . import native
from .design import DEVELOPMENT, TERMINAL
from .run import read_result, submit


def worker(folder):
    started = engine.inspect(folder / "store")
    step = native.mujoco.mj_step
    count = 0

    def measured_step(model, data):
        nonlocal count
        step(model, data)
        count += 1
        if count == 300:
            _write_once(
                folder / "prefix.json",
                {"steps": count, "seconds": float(data.time), "start": started["checkpoint"]},
            )
            os.kill(os.getpid(), signal.SIGKILL)

    native.mujoco.mj_step = measured_step
    engine.resume(
        folder / "store",
        native,
        enrollment=started["enrollment"],
        expected_checkpoint=started["checkpoint"],
    )


def run(folder):
    folder.mkdir(parents=True, exist_ok=False)
    store = folder / "store"
    start = time.perf_counter_ns()
    first = engine.create(store, native, development=DEVELOPMENT[:1], terminal=TERMINAL)
    stage = engine.enroll(
        store, "root", ROOT, expected_checkpoint=first["checkpoint"], expected_parent=None
    )
    launched = time.perf_counter_ns()
    job = subprocess.run(
        [
            sys.executable,
            "-m",
            "examples.qualification.contact_transition.interruption",
            str(folder),
            "--worker",
        ],
        check=False,
        timeout=120,
    )
    ended = time.perf_counter_ns()
    require(job.returncode == -signal.SIGKILL, "worker was not interrupted")
    prefix = decode_json((folder / "prefix.json").read_bytes())
    same(prefix["start"], stage["checkpoint"], "interrupted another enrollment")
    interrupted = engine.inspect(store)
    require(
        interrupted["last_observation"]["status"] == "unknown_after_start"
        and interrupted["in_flight"]
        and not interrupted["completed"],
        "unexpected restoration",
    )
    recovered = engine.resume(
        store, native, enrollment=stage["enrollment"], expected_checkpoint=interrupted["checkpoint"]
    )
    require(
        len(recovered["interrupted"]) == 1 and recovered["completed"][0]["assignment"]["try"] == 1,
        "missing charged retry",
    )
    finished = time.perf_counter_ns()
    # A failed modeled installation following that complete retry must not
    # turn the accepted recipe into an observation of restored hardware.
    final = submit(
        store,
        recovered,
        "change",
        dict(ROOT, mu_milli=500, cone_milli=350, lift_mm=70),
        "interrupted",
    )
    pin = engine.export(
        store, folder / "campaign.nisayon.zip", expected_checkpoint=final["checkpoint"]
    )
    _write_once(folder / "pin.json", pin)
    same(read_result(folder), final, "portable recovery mismatch")
    result = {
        "returncode": job.returncode,
        "prefix": prefix,
        "started": interrupted["checkpoint"],
        "after_kill": interrupted["last_observation"],
        "setup_ns": launched - start,
        "worker_ns": ended - launched,
        "restore_and_retry_ns": finished - ended,
        "commission_export_review_ns": time.perf_counter_ns() - finished,
    }
    _write_once(folder / "cost.json", result)
    print(result, final["last_observation"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    (worker if args.worker else run)(args.folder)

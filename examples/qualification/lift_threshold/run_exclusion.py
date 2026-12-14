"""Acquire additional Lift paths or check their right endpoints in a new process."""

import argparse
import time
import uuid
from pathlib import Path

from nisayon.engine.io import canonical_bytes, decode_json, digest, file_digest
from nisayon.engine.lift_regions import _match, _measure

from .exclusion import PLAN, analyze
from .native import DESIGN, _episode, _identity, _write


def run(root, phase, assets):
    start, cpu = time.perf_counter_ns(), time.process_time_ns()
    if file_digest(DESIGN.with_name("EXCLUSION.md")) != PLAN:
        raise ValueError("changed question")
    discover = phase == "discover"
    if discover:
        root.mkdir(parents=True)
    folder = root / phase
    folder.mkdir()
    process = uuid.uuid4().hex
    _write(folder / "started.json", dict(phase=phase, process=process))
    from nisayon.engine.assets import POLICY_NAME
    from nisayon.engine.lift import LiftExecutor

    executor = LiftExecutor(assets / POLICY_NAME)
    identity = _identity(executor)
    if discover:
        _write(root / "identity.json", identity)
    elif canonical_bytes(identity) != (root / "identity.json").read_bytes():
        raise ValueError("changed environment")
    context = digest(identity)
    setup = time.perf_counter_ns() - start

    def acquire(i, seed, t):
        mode = "cover"
        if not discover:
            reference = decode_json((root / "discover" / f"{i}.json").read_bytes())
            mode, t = "endpoint", _measure(reference)[0].last
        item = dict(seed=seed, mode=mode, threshold=t, context=context, process=process, order=i)
        before, pc = time.perf_counter_ns(), time.process_time_ns()
        _write(folder / f"{i}.start.json", item)
        try:
            observation = _episode(executor, seed, mode, t)
        except Exception as exc:
            _write(
                folder / f"{i}.error.json",
                dict(
                    type=type(exc).__name__,
                    elapsed_ns=time.perf_counter_ns() - before,
                    cpu_ns=time.process_time_ns() - pc,
                ),
            )
            raise
        trial = {
            **item,
            **observation,
            "wall_ns": time.perf_counter_ns() - before,
            "cpu_ns": time.process_time_ns() - pc,
        }
        _write(folder / f"{i}.json", trial)
        print(phase, i, seed, t, len(trial["rows"]), flush=True)
        if discover:
            return trial
        _match(reference, trial)
        return reference

    result = analyze(DESIGN.with_name("transfer.nisayon.zip"), context, acquire)
    _write(
        folder / "completed.json",
        dict(
            process=process,
            calls=result["acquired"],
            wall_ns=time.perf_counter_ns() - start,
            cpu_ns=time.process_time_ns() - cpu,
            setup_ns=setup,
        ),
    )
    print(phase, result["fixed_family"], result["certificate"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["discover", "edges"])
    parser.add_argument("root", type=Path)
    parser.add_argument("--assets", type=Path, required=True)
    args = parser.parse_args()
    run(args.root, args.phase, args.assets)


if __name__ == "__main__":
    main()

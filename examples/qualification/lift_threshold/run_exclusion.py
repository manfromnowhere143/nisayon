"""Acquire additional Lift paths or check their right endpoints in a new process."""

import argparse
import time
import uuid
from pathlib import Path

from nisayon.engine.io import canonical_bytes, decode_json, digest, file_digest
from nisayon.engine.lift_regions import _match, _measure

from . import delay, exclusion, observation, triple
from .native import DESIGN, _episode, _identity, _write


def run(root, phase, assets, delay_test=False, observation_test=False):
    start, cpu = time.perf_counter_ns(), time.process_time_ns()
    protocol, pin = ("DELAY.md", delay.PLAN) if delay_test else ("EXCLUSION.md", exclusion.PLAN)
    if observation_test:
        if delay_test or phase not in ("discover", "edges", "confirm"):
            raise ValueError("observation requires its own discovery and endpoint phases")
        protocol, pin = "OBSERVATION.md", observation.PLAN
    if phase == "confirm" and not observation_test:
        raise ValueError("confirmation requires the observation study")
    if phase == "triple":
        if delay_test:
            raise ValueError("the triple has a separate protocol")
        protocol, pin = "TRIPLE.md", triple.PLAN
    if phase == "witness" and not delay_test:
        raise ValueError("the witness belongs to the delay study")
    if file_digest(DESIGN.with_name(protocol)) != pin:
        raise ValueError("changed question")
    discover = phase in ("discover", "triple")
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

    def capture(i, label, seed, mode, t):
        item = dict(seed=seed, mode=mode, threshold=t, context=context, process=process, order=i)
        before, pc = time.perf_counter_ns(), time.process_time_ns()
        _write(folder / f"{label}.start.json", item)
        try:
            observation = _episode(executor, seed, mode, t)
        except Exception as exc:
            _write(
                folder / f"{label}.error.json",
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
        _write(folder / f"{label}.json", trial)
        print(phase, i, seed, t, len(trial["rows"]), flush=True)
        return trial

    def acquire(i, seed, t):
        if discover:
            return capture(i, i, seed, "cover", t)
        reference = decode_json((root / "discover" / f"{i}.json").read_bytes())
        if phase == "edges":
            edge = capture(i, i, seed, "endpoint", _measure(reference)[0].last)
            _match(reference, edge)
        return reference

    if phase == "triple":
        result = {}
        count = len(triple.CASES)
        triple._history(DESIGN.parent, context)
        for i, (t, seed) in enumerate(triple.CASES):
            capture(i, i, seed, "direct", t)
    elif observation_test:
        result, requests = observation.analyze(DESIGN.parent, context, acquire)
        count = result["acquired"]
        if phase == "confirm":
            for i, ((seed, t), old) in enumerate(requests.items()):
                trial = capture(i, i, seed, "always" if t is None else "direct", t)
                if trial["reset"] != old["reset"]:
                    raise ValueError("confirmation reset changed")
                _match(trial, old)
            count = len(requests)
    elif delay_test:
        result, matched = delay.analyze(DESIGN.parent, context, acquire)
        count = result["acquired"]
        if phase == "witness":
            if not matched:
                raise ValueError("no finite upper bound to challenge")
            for i, (seed, path) in enumerate(matched.items()):
                trial = capture(i, seed, seed, "witness", result["witness"]["threshold"])
                _match(path, trial)
            count = len(matched)
    else:
        result = exclusion.analyze(DESIGN.with_name("transfer.nisayon.zip"), context, acquire)
        count = result["acquired"]
    _write(
        folder / "completed.json",
        dict(
            process=process,
            calls=count,
            wall_ns=time.perf_counter_ns() - start,
            cpu_ns=time.process_time_ns() - cpu,
            setup_ns=setup,
        ),
    )
    print(
        phase,
        count,
        result.get("fixed_family"),
        result.get("status"),
        result.get("least_delay_calls"),
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["discover", "edges", "witness", "triple", "confirm"])
    parser.add_argument("--delay", action="store_true")
    parser.add_argument("root", type=Path)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--observation", action="store_true")
    args = parser.parse_args()
    run(args.root, args.phase, args.assets, args.delay, args.observation)


if __name__ == "__main__":
    main()

"""Conventional single-writer scripts. Use the same native acquisition and review signals."""

import time
import uuid
from pathlib import Path

from nisayon.engine.contact_rules import BRAIN, ROOT, RULE, assess, require, same
from nisayon.engine.declarations import _attempt, _write_once
from nisayon.engine.io import decode_json, digest

from .design import DEVELOPMENT, grid


def schedule():
    for stage, (role, config, inspection) in enumerate(grid()):
        if inspection not in ("ready", "slow"):
            continue
        cells = (
            {"parent": ROOT}
            if role == "root"
            else {
                "parent": ROOT,
                "material_only": dict(ROOT, mu_milli=config["mu_milli"]),
                "controller_only": dict(config, mu_milli=ROOT["mu_milli"]),
                "joint": config,
            }
        )
        for condition in DEVELOPMENT:
            for name, artifact in cells.items():
                yield dict(stage=stage, cell=name, recipe=artifact, condition=condition)


def execute(directory, mode, producer):
    """Precommit a complete stream, retain starts, retry whole assignments once."""
    require(mode in ("full", "reuse"), "unknown baseline")
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=True)
    with _attempt(root, "ordinary", {"mode": mode}):
        plan = {
            "mode": mode,
            "brain": BRAIN,
            "bindings": producer.bindings(),
            "rule": RULE,
            "proposals": grid(),
            "assignments": list(schedule()),
        }
        if (root / "plan.json").exists():
            same(decode_json((root / "plan.json").read_bytes()), plan, "changed stream")
        else:
            _write_once(root / "plan.json", plan)
        acquired = {}
        for i, request in enumerate(plan["assignments"]):
            key = digest([request["recipe"], request["condition"]])
            if mode == "reuse" and key in acquired:
                continue
            for attempt in range(2):
                label = f"{i:03}-{attempt}"
                start = root / (label + ".start.json")
                finish = root / (label + ".result.json")
                if not start.exists():
                    assignment = {
                        **request,
                        "protocol": digest(plan),
                        "draw": uuid.uuid4().hex,
                        "try": attempt,
                    }
                    _write_once(start, assignment)
                    trace = producer.acquire(assignment)
                    same(producer.bindings(), plan["bindings"], "changed producer")
                    _write_once(finish, trace)
                if finish.exists():
                    assignment = decode_json(start.read_bytes())
                    trace = decode_json(finish.read_bytes())
                    same(
                        assignment,
                        {
                            **request,
                            "protocol": digest(plan),
                            "draw": assignment["draw"],
                            "try": attempt,
                        },
                        "assignment changed",
                    )
                    measures = assess(trace, assignment)
                    acquired[key] = i
                    print(
                        mode,
                        label,
                        request["cell"],
                        measures["outcome"],
                        measures["violations"],
                        flush=True,
                    )
                    break
            else:
                raise RuntimeError("both attempts interrupted, qualification unresolved")


if __name__ == "__main__":
    import argparse

    from . import native

    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["full", "reuse"])
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    start = time.perf_counter()
    execute(args.directory, args.mode, native)
    print("elapsed", time.perf_counter() - start)

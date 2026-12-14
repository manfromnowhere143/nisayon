"""Repeat the four selected interventions and move them by one interval."""

import argparse
import secrets
from pathlib import Path
from time import monotonic_ns

from nisayon.engine.contact_rules import same
from nisayon.engine.declarations import _write_once
from nisayon.engine.io import file_digest

from . import plan

INTERVALS = (333, 332, 334)
SELECTED = (15, 16, 17, 18)


def manifest(bindings, run_id):
    base, frame = plan.manifest("retry", bindings, run_id)
    assignments = [dict(base["assignments"][i], interval=k) for k in INTERVALS for i in SELECTED]
    return dict(base, case="neighbors", assignments=assignments), frame


def acquire(folder):
    from . import run

    def sources():
        return {**run.sources(), "challenge": file_digest(Path(__file__))}

    start = monotonic_ns()
    spec, frame = manifest(sources(), secrets.token_hex(32))
    folder.mkdir(parents=True, exist_ok=False)
    _write_once(folder / "plan.json", spec)
    for i, slot in enumerate(spec["assignments"]):
        request = plan.request(spec, i)
        _write_once(folder / f"{i:02}.start.json", request)
        try:
            data = run.execute(request, frame[2])
            same(sources(), spec["bindings"], "changed sources")
            _write_once(folder / f"{i:02}.result.json", data)
        except Exception as exc:
            _write_once(
                folder / f"{i:02}.failed.json",
                {"elapsed_ns": monotonic_ns() - start, "error": type(exc).__name__},
            )
            raise
        print(i, slot["interval"], slot["disabled"], data["count"], flush=True)
    _write_once(folder / "cost.json", {"elapsed_ns": monotonic_ns() - start})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    acquire(parser.parse_args().folder)

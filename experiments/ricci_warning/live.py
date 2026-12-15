"""Serial paced services on the pinned N124 worker and receiver."""

import argparse
import secrets
from pathlib import Path

from nisayon.engine.contact_review import validate_bindings
from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import digest, file_digest

from ..ricci_deadline import study
from ..ricci_recovery import panel
from ..ricci_timing.review import checked
from .cases import DATA, HERE, capacity, case


def binding():
    return panel.sources(True) | {
        "warning/" + name: file_digest(HERE / name)
        for name in (
            "cases.py",
            "trace.py",
            "TRACE.md",
            "sweep.py",
            "actions.py",
            "signals.py",
            "runtime.py",
            "compare.py",
            "WINDOWS.md",
            "WARNINGS.md",
            "live.py",
            "DEV.md",
        )
    }


def selection():
    from .pins import COMPARISON

    folder = DATA / "comparison"
    index = checked(folder / "index.json", COMPARISON)
    result = checked(folder / "result.json", index["files"]["result.json"])
    require(result["selected"] is not None, "no signal earned a timing test")
    return result["action"], result["selected"]


def common(sources):
    import piqp

    from examples.qualification.contact_transition import native

    return dict(
        id=secrets.token_hex(32),
        free=capacity(HERE, 192),
        native=native.bindings(),
        piqp=piqp.__version__,
        sources=sources(),
        choice=list(selection()),
    )


def validate_common(plan, sources):
    validate_bindings(plan["native"])
    same(plan["piqp"], "0.8.1", "unexpected solver")
    same(plan["choice"], list(selection()), "changed treatment")
    same(plan["sources"], sources(), "source mismatch")


def validate(plan):
    validate_common(plan, binding)
    same(plan["phase"], "exposed", "unexpected phase")


def assignments(plan):
    action, chosen = plan["choice"]
    rules = ("original", "immediate", chosen)
    result = []
    for j, name in enumerate(("2D-1", "5D-1", "2A-1")):
        for rule in rules[j:] + rules[:j]:
            result.append(
                case(int(name[0]), name[1], True)
                | dict(name=name, trial=len(result), plan=digest(plan), rule=rule, action=action)
            )
    return result


def run(spec):
    from .runtime import live

    capacity(HERE, 96)
    return live(spec)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    plan = common(binding) | {"phase": "exposed"}
    validate(plan)
    study.acquire(cli.parse_args().out, plan, assignments(plan), run, binding)

"""Fixed assignments. The worker and receiver use A's digest exchange in all arms."""

import secrets
from pathlib import Path

from nisayon.engine.contact_review import validate_bindings
from nisayon.engine.contact_rules import integer, pin, require, same
from nisayon.engine.io import digest, file_digest

from ..ricci_deadline import check, sharing, study
from ..ricci_timing.review import checked
from ..ricci_timing.transfer import assignment

HERE = Path(__file__).parent
EXPOSED = checked(check.BASE / "confirmation/index.json", check.FRESH_INDEX)["plan"]["seeds"]
DEV = ((650, True, False, "AXCBD"),)
BLOCKS = (
    (600, False, False, "ABDC"),
    (650, True, False, "BCAD"),
    (600, False, True, "CDBA"),
    (650, True, True, "DACB"),
    (650, False, False, "CDBA"),
    (600, True, False, "DACB"),
    (650, False, True, "ABDC"),
    (600, True, True, "BCAD"),
)


def sources(fresh):
    files = [
        "bridge.py",
        "service.py",
        "develop.py",
        "problems.py",
        "screen.py",
        "panel.py",
        "NUMERICS.md",
        "../ricci_numerics04/numerical_solver.py",
        "../ricci_numerics04/native/uv.lock",
        "../ricci_deadline/check.py",
        "../ricci_deadline/constraints.py",
        "../ricci_deadline/review.py",
    ]
    if fresh:
        files += ["PLAN.md", "evaluate.py", "review.py", "confirm.py"]
    return sharing.sources() | {"recovery/" + name: file_digest(HERE / name) for name in files}


def validate(plan):
    pin(plan["id"])
    require(plan["phase"] in ("development", "confirmation"), "bad phase")
    fresh = plan["phase"] == "confirmation"
    same(plan["sources"], sources(fresh), "modified design")
    validate_bindings(plan["native"])
    same(plan["piqp"], "0.8.1", "PIQP release")
    if not fresh:
        same(plan["seeds"], EXPOSED[5:6], "wrong development case")
        return
    seeds = plan["seeds"]
    require(len(seeds) == len(set(seeds)) == len(BLOCKS), "missing or duplicate block")
    # Carry forward the earlier exclusions. N123 had six blocks.
    for seed in seeds:
        integer(seed, 2**31, 2**32 - 1)
    from ..ricci_boundary import pins
    from ..ricci_boundary.protocol import prior_seeds
    from ..ricci_state.study import BOUNDARY

    past = BOUNDARY / "evidence"
    used = (
        set(EXPOSED)
        | set(sharing.exposed())
        | prior_seeds()
        | {
            3785845827,
            4097732583,
            checked(past / "index.json", pins.INDEX)["plan"]["seed"],
            checked(past / "messages/index.json", pins.MESSAGES)["plan"]["seed"],
        }
    )
    require(not used.intersection(seeds), "exposed seed")


def assignments(plan):
    specs = []
    blocks = BLOCKS if plan["phase"] == "confirmation" else DEV
    for i, ((mu, delay, pressure, order), seed) in enumerate(
        zip(blocks, plan["seeds"], strict=True)
    ):
        base = assignment(seed)
        for policy in order:
            specs.append(
                {
                    **base,
                    "recipe": {**base["recipe"], "mu_milli": mu},
                    "arm": "A",
                    "policy": policy,
                    "block": i,
                    "trial": len(specs),
                    "plan": digest(plan),
                    "case": "ordinary",
                    "holds": [],
                    "schedule": [],
                    "trace": False,
                    "delay": [31] if delay else [],
                    "pressure": [347, 379] if pressure else [],
                }
            )
    return specs


def collect(out, fresh=False):
    import piqp

    from examples.qualification.contact_transition import native

    from .service import live

    seeds = [2**31 + secrets.randbits(31) for _ in BLOCKS] if fresh else EXPOSED[5:6]
    plan = dict(
        id=secrets.token_hex(32),
        seeds=seeds,
        sources=sources(fresh),
        native=native.bindings(),
        piqp=piqp.__version__,
        phase="confirmation" if fresh else "development",
    )
    validate(plan)
    study.acquire(out, plan, assignments(plan), live, lambda: sources(fresh))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    collect(parser.parse_args().out)

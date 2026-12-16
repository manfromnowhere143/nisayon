"""Immutable design and reconstruction of the balanced trial order."""

from pathlib import Path
from random import SystemRandom

from nisayon.engine.contact_rules import pin, require, same
from nisayon.engine.io import digest, file_digest
from nisayon.qualification.models import fields

from ..ricci_service import protocol as base
from ..ricci_warning import live
from ..ricci_warning.cases import MISSES, case

HERE = Path(__file__).parent
DATA = HERE / "evidence"
ROUTES = ("inline", "relay", "direct")
CONDITIONS = ("ordinary", "worker", "near", "driver", "source")
BLOCKS = (2, 5, 7)
COUNT = 45


def sources():
    paths = (
        "__init__.py",
        "PLAN.md",
        "acquire.py",
        "driver.py",
        "live.py",
        "port.py",
        "protocol.py",
        "score.py",
    )
    return (
        base.sources()
        | {"receiver/" + p: file_digest(HERE / p) for p in paths}
        | {
            "service/" + p: file_digest(HERE.parent / "ricci_service" / p)
            for p in ("eligibility.py", "attestation.py", "pins.py")
        }
    )


def design():
    rng = SystemRandom()
    order = [rng.sample(CONDITIONS, len(CONDITIONS)) for _ in BLOCKS]
    routes = {c: rng.sample(ROUTES, 3) for c in CONDITIONS}
    plan = live.common(sources) | dict(order=order, routes=routes, blocks=rng.sample(BLOCKS, 3))
    assignments(plan)
    return plan


def assignments(plan):
    fields(plan, set("id free native piqp choice sources order routes blocks".split()))
    pin(plan["id"])
    require(plan["free"] >= 512 * (1 << 20), "insufficient original storage")
    live.validate_common(plan, sources)
    same(sorted(plan["blocks"]), list(BLOCKS), "block coverage")
    same(sorted(plan["routes"]), sorted(CONDITIONS), "condition coverage")
    result = []
    spells = {b: case(b, "A", False) for b in BLOCKS}
    for session, (block, order) in enumerate(zip(plan["blocks"], plan["order"], strict=True)):
        same(sorted(order), sorted(CONDITIONS), "incomplete session")
        for condition in order:
            routes = plan["routes"][condition]
            same(sorted(routes), sorted(ROUTES), "wrong comparison")
            j = MISSES[block]
            for route in routes[session:] + routes[:session]:
                result.append(
                    spells[block]
                    | dict(
                        trial=len(result),
                        plan=digest(plan),
                        session=session,
                        action="seat",
                        rule="original",
                        route=route,
                        challenge=condition,
                        focus=j,
                        delay=[j] if condition == "worker" else [],
                        driver=j if condition in ("driver", "near") else None,
                        wait_ns=19_000_000 if condition == "near" else 22_000_000,
                        source=j if condition == "source" else None,
                    )
                )
    same(len(result), COUNT, "trial count")
    return result

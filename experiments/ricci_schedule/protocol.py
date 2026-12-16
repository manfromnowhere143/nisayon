"""Fixed enrollment and bindings for the N128 measured comparisons."""

from pathlib import Path

from nisayon.engine.contact_rules import integer, pin, require, same
from nisayon.engine.io import digest, file_digest
from nisayon.qualification.models import fields

from ..ricci_receiver import protocol as parent
from ..ricci_receiver.pins import INDEX
from ..ricci_timing.review import checked
from ..ricci_warning import live
from ..ricci_warning.cases import case

HERE = Path(__file__).parent
DATA = HERE / "evidence"
R = parent.HERE
TREE = "1065685aa94b9d4f54645a76c7455500b09b3c9a"
# Each row is one comparison. Reverse pair order within each stratum.
NATURAL = (("ordinary", 7, 489), ("ordinary", 2, 197), ("worker", 5, 31), ("worker", 7, 31))
HOLDS = (
    ("wait", 7, 489),
    ("before", 2, 197),
    ("after", 5, 724),
    ("driver", 2, 325),
    ("relay", 2, 325),
    ("source", 2, 325),
)
PHASES = (
    ("observer", NATURAL, ("off", "trace")),
    ("wait", NATURAL + HOLDS, ("trace", "short")),
    ("source", (("budget", 2, 325), ("budget", 7, 31)), ("trace", "earlier")),
    ("light", NATURAL, ("off", "light")),
)
COUNT = sum(2 * len(cases) for _, cases, _ in PHASES)


def sources():
    return (
        parent.sources()
        | {
            "receiver/" + k: file_digest(R / k)
            for k in ("replay.py", "audit.py", "reader.py", "pins.py", "review.py")
        }
        | {
            "schedule/" + k: file_digest(HERE / k)
            for k in (
                "PLAN.md",
                "__init__.py",
                "protocol.py",
                "record.py",
                "trace.py",
                "design.py",
                "events.py",
                "rules.py",
                "test_events.py",
            )
        }
    )


def order():
    rows = []
    for phase, cases, arms in PHASES:
        for idx, (name, b, j) in enumerate(cases):
            reverse = (idx % 2 == 1) ^ (phase in ("wait", "light"))
            for arm in arms[::-1] if reverse else arms:
                rows.append([phase, name, b, j, arm])
    return rows


def freeze():
    return live.common(sources) | dict(
        parent=INDEX,
        tree=TREE,
        order=order(),
        power="AC Power",
        seeds={str(b): case(b, "A", False)["condition"] for b in parent.BLOCKS},
    )


def assignments(plan):
    fields(plan, set("id native piqp free sources choice order parent tree power seeds".split()))
    live.validate_common(plan, sources)
    pin(plan["id"])
    require(plan["free"] >= 1024 * 2**20, "initial storage")
    same(
        [plan["parent"], plan["tree"], plan["order"], plan["power"]],
        [INDEX, TREE, order(), "AC Power"],
        "design changed",
    )
    checked(R / "evidence/measured/index.json", INDEX)
    resets = {b: case(b, "A", False) for b in parent.BLOCKS}
    same(plan["seeds"], {str(b): r["condition"] for b, r in resets.items()}, "different resets")
    specs = []
    for i, (phase, name, b, j, arm) in enumerate(order()):
        specs.append(
            resets[b]
            | dict(
                trial=i,
                session=i // 2,
                plan=digest(plan),
                action="seat",
                rule="original",
                route="relay" if name == "relay" else "direct",
                challenge=name,
                focus=j,
                phase=phase,
                mode=arm,
                delay=[j] if name == "worker" else [],
                wait_ns=22_000_000,
                driver=j if name in ("driver", "relay") else None,
                source=j if name in ("source", "budget") and arm != "earlier" else None,
            )
        )
    return specs


def quiet(m):
    return m["power"] == "AC Power" and m["idle_percent"] >= 70 and not m["warning"]


def phase_range(phase):
    integer(phase, 0, len(PHASES) - 1)
    return [i for i, s in enumerate(order()) if s[0] == PHASES[phase][0]]

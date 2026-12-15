"""Fixed inputs for the availability experiment. The dispatch rule sees only a forecast."""

from pathlib import Path

from nisayon.engine.contact_rules import require
from nisayon.engine.io import digest, file_digest

from ..ricci_timing.contract import CASES, WINDOW
from ..ricci_timing.pins import DISPATCH, TRANSFER
from ..ricci_timing.review import RECORDS, checked
from ..ricci_timing.transfer import assignment, sources

HERE = Path(__file__).parent
LOAD_FILE = RECORDS / "dispatch/00.json.gz"
LOAD_SHA = "48b86506426b85a3995d0b54cc0e99ff98f590807520a097a9fdb599903f3e2e"
RULES = ("immediate", "pending", "protect", "protect_pending", "skip")
# Actual envelope. The two B30 controls differ only in the worker timer.
CONDITIONS = {
    "B30": ("B", 30, "staged"),
    "B41": ("B", 41, "staged"),
    "A41": ("A", 41, "staged"),
    "clear": ("ordinary", 0, "staged"),
    "original": ("B", 30, "single"),
}


def schedule():
    cells = []
    for shift, name in enumerate(("B30", "B41", "A41", "clear")):
        for rule in RULES[shift:] + RULES[:shift]:
            cells.append((name, rule, "B"))
            if (name, rule) == ("B30", "protect"):
                cells.append(("original", "protect", "B"))
            if (name, rule) == ("A41", "skip"):
                cells.append(("A41", "skip", "A"))
    return [
        (name, rule, forecast, load)
        for i, (name, rule, forecast) in enumerate(cells)
        for load in ((0, 1) if i % 2 == 0 else (1, 0))
    ]


ORDER = schedule()


def policy(rule, forecast):
    """Compile a static calendar before the worker, jobs or any actual hold are visible."""
    require(rule in RULES and forecast in ("A", "B"), "unknown calendar")
    reserved = CASES[forecast][1]
    omitted = frozenset(
        t
        for t in WINDOW
        if t not in reserved
        and (rule == "skip" or (rule.startswith("protect") and t + 1 in reserved))
    )
    return rule in ("pending", "protect_pending"), omitted


def prior_seeds():
    seeds = checked(RECORDS / "transfer/index.json", TRANSFER)["plan"]["seeds"]
    previous = checked(RECORDS / "dispatch/index.json", DISPATCH)["plan"]["seeds"]
    return set(seeds + previous)


def bindings():
    return (
        sources()
        | {
            "timing/" + name: file_digest(HERE.parent / "ricci_timing" / name)
            for name in ("dispatch.py", "pins.py")
        }
        | {
            "boundary/" + name: file_digest(HERE / name)
            for name in ("PLAN.md", "protocol.py", "service.py", "run.py", "review.py", "bounds.py")
        }
    )


def treatment(plan, index):
    name, _, _, _ = ORDER[index]
    # As in N120, the transport envelope never becomes part of the sensor observation.
    return {
        **assignment(plan["seed"]),
        "trial": index,
        "case": CONDITIONS[name][0],
        "plan": digest(plan),
    }

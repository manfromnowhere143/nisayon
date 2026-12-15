"""Frozen block order, eligibility and paired finite-panel decision."""

from pathlib import Path

from nisayon.engine.contact_rules import integer, pin, require, same
from nisayon.engine.io import digest, file_digest

from ..ricci_boundary.pins import INDEX, MESSAGES
from ..ricci_boundary.protocol import HERE as BOUNDARY
from ..ricci_boundary.protocol import bindings, prior_seeds
from ..ricci_timing.review import checked
from ..ricci_timing.transfer import assignment
from .protocol import ARMS

HERE = Path(__file__).parent
CONDITIONS = (
    (600, ()),
    (650, (226, 229)),
    (600, (299,)),
    (650, (680,)),
    (600, (298, 301)),
    (650, ()),
    (600, (226, 229)),
    (650, (299,)),
    (600, (680,)),
    (650, (298, 301)),
)
WIDTH = len(ARMS)
COUNT = len(CONDITIONS) * WIDTH


def order(block):
    seq = [ARMS[(block + i) % WIDTH] for i in (0, 1, 4, 2, 3)]
    return seq if block < WIDTH else seq[::-1]


def sources():
    return (
        bindings()
        | {
            "state/" + name: file_digest(HERE / name)
            for name in (
                "PLAN.md",
                "DEVELOPMENT.md",
                "protocol.py",
                "trial.py",
                "worker.py",
                "develop.py",
                "study.py",
                "acquire.py",
                "audit.py",
                "evaluate.py",
            )
        }
        | {
            "engine/contact_review": file_digest(
                HERE.parents[1] / "src/nisayon/engine/contact_review.py"
            )
        }
    )


def check_design(plan):
    pin(plan["id"])
    seeds = plan["seeds"]
    require(len(seeds) == len(set(seeds)) == len(CONDITIONS), "duplicate or missing seed")
    for seed in seeds:
        integer(seed, 2**31, 2**32 - 1)
    past = BOUNDARY / "evidence"
    exposed = {
        checked(past / "index.json", INDEX)["plan"]["seed"],
        checked(past / "messages/index.json", MESSAGES)["plan"]["seed"],
    }
    require(not (set(seeds) & (prior_seeds() | exposed | {3785845827, 4097732583})), "exposed seed")
    same(plan["sources"], sources(), "experiment changed")


def treatment(plan, i):
    block, position = divmod(integer(i, 0, COUNT - 1), WIDTH)
    mu, holds = CONDITIONS[block]
    spec = assignment(plan["seeds"][block])
    return {
        **spec,
        "recipe": {**spec["recipe"], "mu_milli": mu},
        "arm": order(block)[position],
        "holds": list(holds),
        "case": "ordinary",
        "trial": i,
        "plan": digest(plan),
    }


def paired(blocks, a, b):
    diffs = []
    lo = hi = 0
    new = []
    for i, block in enumerate(blocks):
        x, y = block[a], block[b]
        delta = int(x["outcome"] == "supported") - int(y["outcome"] == "supported")
        diffs.append(delta)
        lo += delta - int(y["outcome"] == "unresolved")
        hi += delta + int(x["outcome"] == "unresolved")
        if set(x["violations"]) - set(y["violations"]):
            new.append(i)
    n = len(blocks)
    net = sum(diffs)
    return {
        "wins": [i for i, d in enumerate(diffs) if d > 0],
        "losses": [i for i, d in enumerate(diffs) if d < 0],
        "ties": diffs.count(0),
        "difference": net / n,
        "leave_one_out": [(net - max(diffs)) / (n - 1), (net - min(diffs)) / (n - 1)],
        "unresolved_bounds": [lo / n, hi / n],
        "new_violations": new,
    }


def decide(live, fixed):
    def panel(rows):
        require(
            len(rows) == len(CONDITIONS) and all(set(b) == set(ARMS) for b in rows),
            "incomplete panel",
        )
        return {
            "completions": {a: sum(b[a]["outcome"] == "supported" for b in rows) for a in ARMS},
            "pairs": {
                a + b: paired(rows, a, b)
                for a, b in (("B", "A"), ("D", "C"), ("E", "C"), ("E", "D"))
                + tuple((a, b) for a in "CDE" for b in "ABE" if a != b)
            },
        }

    measured, controlled = panel(live), panel(fixed)

    def qualifies(a, base):
        for b in base:
            for p, minimum in ((measured, 2), (controlled, 1)):
                c = p["pairs"][a + b]
                if len(c["wins"]) < minimum or c["losses"] or c["new_violations"]:
                    return False
        return True

    wins = measured["completions"]
    eligible = [a for a in "DC" if qualifies(a, "ABE")]
    choice = max(eligible, key=wins.get, default=None)
    if wins["E"] >= max(wins["C"], wins["D"]) and qualifies("E", "AB"):
        choice = "E"
    return {"measured": measured, "controlled": controlled, "further_testing": choice}

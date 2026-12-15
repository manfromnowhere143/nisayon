"""Fixed archive burden, comparator schedules and paired decision."""

from pathlib import Path

from nisayon.engine.contact_review import validate_bindings
from nisayon.engine.contact_rules import integer, pin, require, same
from nisayon.engine.io import digest, file_digest

from ..ricci_boundary import pins as prior
from ..ricci_boundary.protocol import prior_seeds
from ..ricci_state import pins
from ..ricci_state import study as state
from ..ricci_timing.review import checked
from ..ricci_timing.transfer import assignment
from . import study
from .archive import RULES

HERE = Path(__file__).parent
DIAGNOSIS = "59c0d3b79307b3661bdb621a26c4f64707ff48b01c42ae62b1199fe626953526"
BLOCKS = (
    (600, None, (0, 1, 2)),
    (650, 680, (1, 2, 0)),
    (600, 299, (2, 0, 1)),
    (650, 299, (0, 2, 1)),
    (600, 680, (2, 1, 0)),
    (650, None, (1, 0, 2)),
)


def sources():
    return study.sources() | {
        "deadline/" + name: file_digest(HERE / name)
        for name in ("SHARING.md", "archive.py", "service.py", "sharing.py", "compare.py")
    }


def exposed():
    return checked(state.HERE / "evidence/panel/index.json", pins.PANEL)["plan"]["seeds"]


def validate(plan):
    pin(plan["id"])
    validate_bindings(plan["native"])
    same(plan["sources"], sources(), "changed intervention")
    require(
        checked(HERE / "evidence/diagnosis.json", DIAGNOSIS)["decision"]["pass"], "diagnostic gate"
    )
    seeds = plan["seeds"]
    if plan["phase"] == "development":
        same(seeds, exposed()[:1], "wrong development seed")
        return
    same(plan["phase"], "confirmation", "undeclared phase")
    require(len(set(seeds)) == len(seeds) == len(BLOCKS), "missing or duplicate reset")
    for seed in seeds:
        integer(seed, 2**31, 2**32 - 1)
    folder = state.BOUNDARY / "evidence"
    used = (
        set(exposed())
        | prior_seeds()
        | {
            checked(folder / "index.json", prior.INDEX)["plan"]["seed"],
            checked(folder / "messages/index.json", prior.MESSAGES)["plan"]["seed"],
            3785845827,
            4097732583,
        }
    )
    require(not used.intersection(seeds), "reused reset")


def assignments(plan):
    result = []
    blocks = ((600, 299, (0, 1, 2)),) if plan["phase"] == "development" else BLOCKS
    for (mu, onset, order), seed in zip(blocks, plan["seeds"], strict=True):
        base = assignment(seed)
        for pos in order:
            result.append(
                {
                    **base,
                    "arm": "A",
                    "case": "ordinary",
                    "holds": [],
                    "trace": False,
                    "schedule": [],
                    "trial": len(result),
                    "plan": digest(plan),
                    "recipe": {**base["recipe"], "mu_milli": mu},
                    "rule": RULES[pos],
                    "arrival": onset,
                }
            )
    return result


def pairs(blocks, a, b, field):
    changes = [int(block[a][field]) - int(block[b][field]) for block in blocks]
    return {
        "wins": [i for i, c in enumerate(changes) if c == 1],
        "losses": [i for i, c in enumerate(changes) if c == -1],
        "ties": changes.count(0),
        "difference": sum(changes) / len(changes),
        "leave_one_out": [(sum(changes) - c) / (len(changes) - 1) for c in changes],
    }


def decide(rows):
    same(
        [r["rule"] for r in rows],
        [RULES[i] for _, _, order in BLOCKS for i in order],
        "wrong panel",
    )
    blocks = [{r["rule"]: r for r in rows[i : i + 3]} for i in range(0, len(rows), 3)]
    comparisons = {}
    eligible = {}
    for a, b in (("fixed", "batch"), ("budget", "batch"), ("budget", "fixed")):
        task = pairs(blocks, a, b, "task")
        joint = pairs(blocks, a, b, "joint")
        matched = [
            i
            for i in task["wins"]
            if blocks[i][a]["prefix"] is not None
            and blocks[i][a]["prefix"] == blocks[i][b]["prefix"]
        ]
        comparisons[a + "-" + b] = {
            "task": task,
            "joint": joint,
            "matched_task_wins": matched,
            "motion_sensitivity": state.paired(
                [{k: v["measured"] for k, v in x.items()} for x in blocks], a, b
            )["unresolved_bounds"],
        }
        no_loss = not task["losses"] and not joint["losses"]
        if b == "batch":
            eligible[a] = (
                no_loss
                and len(matched) >= 2
                and len(joint["wins"]) >= 2
                and all(
                    not x[a]["measured"]["violations"]
                    and (x[a]["task"] if arrival is None else x[a]["archive_ok"])
                    for x, (_, arrival, _) in zip(blocks, BLOCKS, strict=True)
                )
            )
        else:
            eligible[a] = eligible[a] and no_loss and (not eligible[b] or bool(joint["wins"]))
    return {
        "comparisons": comparisons,
        "eligible": eligible,
        "further_testing": "budget"
        if eligible["budget"]
        else "fixed"
        if eligible["fixed"]
        else None,
    }

"""After seeing the outcomes, isolate the observed losses in blocks 3 and 5."""

import argparse
from itertools import product
from pathlib import Path

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import digest, write_json

from ..ricci_timing.contract import PERIOD
from ..ricci_timing.loss import compare, history
from ..ricci_timing.review import checked


def simulate(spec, reject, skip):
    """Change only selection of one computed reply and initiation of one other job."""
    from ..ricci_state.trial import Direct, simulation

    require(spec["arm"] == "A" and not spec["holds"], "unexpected controller")
    applied = []

    class Prescribed(Direct):
        def start(self, job):
            if job["tick"] == skip:
                applied.append(skip)
                return None
            return super().start(job)

        def select(self, slot, target):
            if reject is not None and target == reject * PERIOD:
                require(slot["reply"]["accept"], "already vetoed")
                applied.append(reject)
                return None
            return super().select(slot, target)

    run = simulation(spec)
    run.__globals__["Direct"] = Prescribed
    record, verdict = run(spec)
    same(applied, [t for t in (reject, skip) if t is not None], "loss not reached")
    return history(record["events"]), verdict


def verify_edge(before, after, tick):
    # New command now, physical application one interval later.
    diff = compare(before, after)
    same(diff["issued"], tick, "wrong command divergence")
    same(diff["applied"], tick + 1, "wrong application delay")
    for key in ("sensor", "physics", "drive"):
        require(diff[key] is None or diff[key] > tick, "changed past")
    return diff


def study():
    from .check import BASE, FRESH_INDEX, FRESH_REPORT

    panel = checked(BASE / "confirmation/index.json", FRESH_INDEX)
    report = checked(BASE / "confirmation.json", FRESH_REPORT)
    same(report["index"], FRESH_INDEX, "wrong panel")
    results = []
    for first, late, expired in ((9, 300, 328), (15, 31, None)):
        rows = report["trials"][first : first + 3]
        same(rows[0]["losses"]["deadline"], [late], "wrong late result")
        skips = [None] if expired is None else [None, expired]
        same(rows[0]["losses"]["expired"], skips[1:], "wrong missed start")
        packet = checked(BASE / "confirmation" / f"{first:02}.json.gz", panel["trials"][first])
        histories = {}
        for reject, skip in product((None, late), skips):
            h, outcome = simulate(packet["record"]["spec"], reject, skip)
            histories[reject, skip] = h
            edges = {}
            if reject is not None:
                edges["reject"] = verify_edge(histories[None, skip], h, reject)
            if skip is not None:
                edges["skip"] = verify_edge(histories[reject, None], h, skip)
            if reject == late and skip == expired:
                observed = rows[:1]
            elif reject is skip is None:
                observed = rows[1:]
            else:
                observed = []
            for trial in observed:
                same(digest(h), trial["history"], "measured history changed")
                same(outcome, trial["measured"], "measured outcome changed")
            results.append(
                {
                    "block": first // 3,
                    "reject": reject,
                    "skip": skip,
                    "reproduces": [r["index"] for r in observed],
                    "history": digest(h),
                    "first_changes": edges,
                    "verdict": outcome,
                }
            )
    return {"panel": FRESH_INDEX, "runs": results}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--save", type=Path)
    args = cli.parse_args()
    result = study()
    if args.save:
        write_json(args.save, result)
    else:
        from .check import BASE, SENSITIVITY

        same(result, checked(BASE / "sensitivity.json", SENSITIVITY), "fixed runs changed")
    for row in result["runs"]:
        print(row["block"], row["reject"], row["skip"], row["verdict"]["outcome"])

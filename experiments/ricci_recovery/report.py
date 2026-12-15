"""Read all attempts. Recompute numerical and physical decisions only in native mode."""

import argparse
from collections import Counter
from statistics import median

from nisayon.engine.contact_rules import require, same

from ..ricci_state.report import distribution
from ..ricci_timing.review import checked
from . import confirm, figure, gap, pins, review

BASE = confirm.BASE


def aggregate(trials):
    opportunities = [job for t in trials for job in t["opportunities"]]
    retries = [j for j in opportunities if j["qp"]["second"] is not None]

    def count(key):
        return sum((Counter(t[key]) for t in trials), Counter())

    def timing(key):
        return median(t["metrics"][key]["median"] for t in trials)

    def ages(key):
        return distribution([j[key] for j in retries])

    return {
        "complete": [t["block"] for t in trials if t["measured"]["outcome"] == "supported"],
        "outcomes": dict(Counter(t["measured"]["outcome"] for t in trials)),
        "routes": dict(count("routes")),
        "ticks": sum(t["ticks"] for t in trials),
        "started": sum(t["started"] for t in trials),
        "late": sum(t["late"] for t in trials),
        "missed": sum(t["missed_starts"] for t in trials),
        "fallbacks": sum(t["cost"]["guard_ticks"] for t in trials),
        "vetoes": sum(len(t["all_veto_ticks"]) for t in trials),
        "longest_veto": max(t["max_consecutive_vetoes"] for t in trials),
        "longest_fallback": max(t["max_consecutive_fallbacks"] for t in trials),
        "reasons": dict(count("reasons")),
        "median_validation_ns": timing("validated_age_ns"),
        "median_available_ns": timing("available_age_ns"),
        "wall_ns": sum(t["cost"]["wall_with_drain_ns"] for t in trials),
        "worker_cpu_ns": sum(t["cost"]["worker_with_drain_ns"] for t in trials),
        "driver_cpu_ns": sum(t["cost"]["cpu_ns"] for t in trials),
        "second_solves": len(retries),
        "second_qualified": sum(j["qp"]["second"]["qualified"] for j in retries),
        "second_after_cutoff": sum(j["qp"]["marks"]["qualified"] > 18_750_000 for j in retries),
        "second_late": sum(j["late"] for j in retries),
        "second_selected": sum(j["selected"] for j in retries),
        "second_applied": sum(j["applied"] for j in retries),
        "second_validation_ns": ages("validated"),
        "second_available_ns": ages("available"),
        "second_elapsed_ns": distribution(
            [j["qp"]["marks"]["qualified"] - j["qp"]["marks"]["checked"] for j in retries]
        ),
    }


def followup(replay=False):
    """Check post hoc evidence separately. Nothing here selects a policy."""
    probes = checked(BASE / "edges.json", pins.EDGES)
    same(probes["controlled"], confirm.CONTROLLED[10], "wrong probe history")
    control = checked(BASE / "controlled/10.json.gz", probes["controlled"])[2]
    diag, qp = control["jobs"][probes["tick"]]
    for call in probes["calls"]:
        log = call["qp"]
        same(call["estimate"], diag["estimate"], "changed estimate")
        same(call["before"], diag["before"], "changed primal")
        same(log["first"], qp["first"], "changed primary")
        same(review.route("C", log, call), log["route"], "wrong time gate")
        same(call["accept"], log["route"] == "rescue", "wrong proposal")
        mark = call["stage"]
        if mark is not None:
            require(log["marks"][mark] >= call["hold_until_ns"], "early return")
        require(max(log["marks"].values()) <= call["elapsed_ns"], "incomplete timing")
        if log["second"] is not None:
            same(log["second"], qp["second"], "changed alternative")
            same(call["candidate"], diag["candidate"], "lost qualified primal")
        else:
            same(call["candidate"], call["before"], "unearned primal")

    fixed = checked(BASE / "sensitivity.json", pins.FIXED)
    pairs = checked(BASE / "falls.json", pins.FALLS)
    same(fixed["panel"], pins.INDEX, "different panel")
    same(pairs["report"], pins.REPORT, "different falls")
    if replay:
        from . import falls, sensitivity

        same(sensitivity.run(pins.INDEX), fixed, "changed fixed calendar")
        same(falls.run(), pairs, "changed single loss")


def check(replay=False):
    systems = checked(BASE / "problems.json.gz", pins.PROBLEMS)
    require(figure.chart(systems) == (BASE.parent / "ankle.svg").read_bytes(), "changed figure")
    expected_gap = checked(BASE / "gap.json", pins.GAP)
    same(gap.verify(systems, None if replay else expected_gap), expected_gap, "wrong gap")
    screened = checked(BASE / "screen.json", confirm.SCREEN)
    same(screened["problems"], pins.PROBLEMS, "different offline cases")
    if replay:
        from . import screen

        same(screen.screen(True), screened, "different numerical result")
    for case, sha in confirm.CONTROLLED.items():
        block = checked(BASE / f"controlled/{case}.json.gz", sha)
        if replay:
            from .develop import block as execute

            same(execute(case), block, "different fixed trajectory")
    dev = review.review(BASE / "development", confirm.DEVELOPMENT, replay)
    same(dev, checked(BASE / "development.json", confirm.REPORT), "development report mismatch")
    observed = review.review(BASE / "confirmation", pins.INDEX, replay)
    retained = checked(BASE / "confirmation.json", pins.REPORT)
    same(observed, retained if replay else retained | {"decision": None}, "fresh report mismatch")
    from .evaluate import decide

    same(decide(observed["trials"]), retained["decision"], "wrong paired arithmetic")
    return observed


def summarize(rows):
    return {arm: aggregate([t for t in rows if t["policy"] == arm]) for arm in "ABCD"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--replay", action="store_true")
    cli.add_argument(
        "--followup", action="store_true", help="also recompute the exploratory branches"
    )
    args = cli.parse_args()
    followup(args.followup)
    result = check(args.replay)
    for arm, data in summarize(result["trials"]).items():
        print(
            arm,
            len(data["complete"]),
            "complete",
            data["vetoes"],
            "vetoes",
            data["late"],
            "late",
            data["missed"],
            "missed starts",
            data["second_applied"],
            "rescues applied",
        )
    if result["decision"] is None:
        print("Selection withheld pending native replay")
    else:
        print("Further testing", result["decision"]["further_testing"])

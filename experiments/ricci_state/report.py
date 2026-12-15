"""Present measured jobs and paired task outcomes. Only native replay yields a decision."""

import argparse
import json
from collections import Counter, defaultdict
from math import ceil
from pathlib import Path
from statistics import median

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import canonical_bytes, digest

from ..ricci_timing.contract import PERIOD
from ..ricci_timing.loss import history
from ..ricci_timing.review import checked
from .evaluate import review
from .protocol import ARMS
from .study import HERE, WIDTH


def distribution(values):
    xs = sorted(values)
    if not xs:
        return None
    n = len(xs)
    return {
        "n": n,
        "sum": sum(xs),
        "median": median(xs),
        "p95": xs[ceil(n * 0.95) - 1],
        "p99": xs[ceil(n * 0.99) - 1],
        "max": xs[-1],
    }


def longest(ticks):
    previous = None
    best = run = 0
    for t in ticks:
        run = run + 1 if previous is not None and t == previous + 1 else 1
        best = max(best, run)
        previous = t
    return best


def measurements(packet, result):
    record = packet["record"]
    spec = record["spec"]
    rows = record["events"]
    origin = record["origin"]
    lost = result["losses"]
    reasons = Counter()
    vetoes = []
    values = defaultdict(list)
    jobs = iter(packet["jobs"])
    changes = []
    for t, row in enumerate(rows):
        target = origin + t * PERIOD
        values["latch_lag_ns"].append(row["latched"] - target)
        values["selection_lag_ns"].append(row["selected"] - target - PERIOD)
        slot = row["job"]
        if slot is None:
            continue
        diag, times, _ = next(jobs)
        if diag["reasons"]:
            vetoes.append(t)
            reasons.update(diag["reasons"])
        if diag["after"] != diag["candidate"]:
            changes.append(t)
        for k in ("residual", "absolute", "dynamics", "iterations"):
            if diag[k] is not None:
                values[k].append(diag[k])
        reply = slot["reply"]
        durations = {
            "dispatch": slot["sent"] - target,
            "input_to_worker": times["begin"] - slot["sent"],
            "job_identity": times["snapshot"] - times["begin"],
            "checkpoint": times["entry"] - times["snapshot"],
            "computation": times["returned"] - times["entry"],
            "thread_cpu": times["cpu"],
            "await_reply": reply["sent"] - times["returned"],
            "reply_to_receiver": slot["received"] - reply["sent"],
            "validation": slot["validated"] - slot["received"],
            "validated_age": slot["validated"] - target,
            "generation": times["responding"] - times["generating"],
            "feedback_to_worker": times["receipt"] - times["responding"],
            "feedback_check": times["checked"] - times["receipt"],
            "treatment": times["treated"] - times["checked"],
            "availability_notice": slot["ready"] - slot["free"],
            "post_validation": slot["ready"] - slot["validated"],
            "available_age": slot["ready"] - target,
        }
        if t in lost["deadline"]:
            durations["late_treatment"] = durations["treatment"]
            durations["late_post_validation"] = durations["post_validation"]
        else:
            durations["timely_post_validation"] = durations["post_validation"]
        for name, value in durations.items():
            values[name + "_ns"].append(value)
    fallback = [i for i, r in enumerate(rows) if not r["issued"]["accept"]]
    applied = sum(r["issued"]["accept"] for r in rows[:-1])
    first = spec["holds"][0] if spec["holds"] else None
    cost = record["trace"]["cost"]
    info = {
        "index": spec["trial"],
        "arm": spec["arm"],
        "seed": spec["condition"]["seed"],
        "mu_milli": spec["recipe"]["mu_milli"],
        "holds": spec["holds"],
        "end": record["trace"]["end"],
        "ticks": len(rows),
        "started": len(packet["jobs"]),
        "missed_starts": len(rows) - len(packet["jobs"]),
        "late": len(lost["deadline"]),
        "all_veto_ticks": vetoes,
        "max_consecutive_vetoes": longest(vetoes),
        "max_consecutive_timely_vetoes": longest(lost["veto"]),
        "max_consecutive_fallbacks": longest(fallback),
        "reasons": dict(reasons),
        "changed_vector": changes,
        "selected": len(rows) - len(fallback),
        "applied_selected": applied,
        "overruns": [i for i, r in enumerate(rows) if r["integrated"] > origin + (i + 1) * PERIOD],
        "prior_history": digest(history(rows[:first]))
        if first is not None and len(rows) > first
        else None,
        "cost": {
            **cost,
            "wall_with_drain_ns": record["total_ns"],
            "worker_cpu_ns": record["worker_cpu"],
            "worker_with_drain_ns": packet["worker_total_ns"],
        },
        "metrics": {k: distribution(v) for k, v in values.items()},
    }
    return info, values


def report(folder, index_pin, replay):
    data = review(folder, index_pin, replay)
    index = checked(folder / "index.json", index_pin)
    metrics = {a: defaultdict(list) for a in ARMS}
    prior_end = 0
    for i, row in enumerate(data["trials"]):
        packet = checked(folder / f"{i:02}.json.gz", index["trials"][i])
        record = packet["record"]
        require(prior_end <= record["origin"], "overlapping trials")
        prior_end = record["events"][-1]["selected"]
        info, values = measurements(packet, row)
        row.update(info)
        for k, series in values.items():
            metrics[info["arm"]][k].extend(series)
    totals = {}
    for arm, m in metrics.items():
        subset = [r for r in data["trials"] if r["arm"] == arm]
        totals[arm] = {
            "outcomes": dict(Counter(r["measured"]["outcome"] for r in subset)),
            "as_planned": sum(r["as_planned"] for r in subset),
            "ticks": sum(r["ticks"] for r in subset),
            "started": sum(r["started"] for r in subset),
            "late": sum(r["late"] for r in subset),
            "missed_starts": sum(r["missed_starts"] for r in subset),
            "vetoes": sum(len(r["all_veto_ticks"]) for r in subset),
            "timely_vetoes": sum(len(r["losses"]["veto"]) for r in subset),
            "max_consecutive_vetoes": max(r["max_consecutive_vetoes"] for r in subset),
            "max_consecutive_timely_vetoes": max(
                r["max_consecutive_timely_vetoes"] for r in subset
            ),
            "fallbacks": sum(r["cost"]["guard_ticks"] for r in subset),
            "overruns": sum(len(r["overruns"]) for r in subset),
            "changes": sum(len(r["changed_vector"]) for r in subset),
            "cost": {
                k: sum(r["cost"][k] for r in subset)
                for k in ("wall_with_drain_ns", "cpu_ns", "worker_with_drain_ns")
            },
            "metrics": {k: distribution(v) for k, v in m.items()},
        }
    contrasts = {}
    for a, b in ("BA", "CB", "DB", "EA"):
        pairs = defaultdict(list)
        for pos in range(0, len(data["trials"]), WIDTH):
            block = {t["arm"]: t for t in data["trials"][pos : pos + WIDTH]}
            for k in (
                "generation_ns",
                "checkpoint_ns",
                "post_validation_ns",
                "available_age_ns",
                "computation_ns",
                "feedback_to_worker_ns",
            ):
                x, y = (block[arm]["metrics"].get(k) for arm in (a, b))
                if x and y:
                    pairs[k].append(x["median"] - y["median"])
        contrasts[a + b] = {k: {"blocks": v, "median": median(v)} for k, v in pairs.items()}
    return {
        "index": index_pin,
        "elapsed_ns": index["elapsed_ns"],
        "native_replay": replay,
        "arms": totals,
        "paired_medians": contrasts,
        **data,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true")
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--sha256")
    parser.add_argument("--save", type=Path)
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    if args.directory or args.sha256:
        if not (args.directory and args.sha256):
            parser.error("supply both directory and trusted index SHA-256")
        folder, index = args.directory, args.sha256
    else:
        from .pins import PANEL

        folder, index = HERE / "evidence/panel", PANEL
    data = report(folder, index, args.replay)
    if args.save:
        with args.save.open("xb") as stream:
            stream.write(canonical_bytes(data) + b"\n")
    if not args.directory and args.replay:
        from .pins import REPORT

        same(data, checked(HERE / "evidence/report.json", REPORT), "changed replay report")
    if args.full:
        print(json.dumps(data, indent=2))
    else:
        for arm, r in data["arms"].items():
            print(arm, r["outcomes"], r["late"], "late", r["missed_starts"], "missed starts")
        if data["decision"]:
            print("Controlled", data["decision"]["controlled"]["completions"])
            print("Advance", data["decision"]["further_testing"])
        else:
            print("Decision withheld pending native replay")


if __name__ == "__main__":
    main()

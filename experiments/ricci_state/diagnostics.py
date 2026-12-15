"""Describe the fixed histories independently. These summaries never select a policy."""

import argparse
from collections import Counter
from pathlib import Path

from nisayon.engine.contact_rules import same
from nisayon.engine.io import canonical_bytes, digest

from ..ricci_timing.loss import history
from ..ricci_timing.review import checked
from .report import distribution, longest
from .study import COUNT, HERE, WIDTH, check_design, treatment


def describe(spec):
    from .trial import controlled

    record, score, jobs = controlled(spec)
    path = history(record["events"])
    by_tick = {j["tick"]: j for j in jobs}
    vetoes = [j for j in jobs if j["reasons"]]
    result = {
        "trial": spec["trial"],
        "arm": spec["arm"],
        "controlled": score,
        "fixed_history": digest(path),
        "fixed_jobs": digest(jobs),
        "iterations": distribution([j["iterations"] for j in jobs if j["iterations"] is not None]),
        "residual": distribution([j["residual"] for j in jobs if j["residual"] is not None]),
        "status": dict(Counter(j["status"] for j in jobs)),
        "vetoes": vetoes,
        "max_consecutive_vetoes": longest(j["tick"] for j in vetoes),
        "fallbacks": [i for i, r in enumerate(record["events"]) if not r["issued"]["accept"]],
        "first": None,
    }
    if spec["holds"]:
        t = spec["holds"][0]
        if t + 2 in by_tick:
            # The first subsequent decision has not affected the plant yet.
            # Check the complete prior motion and incoming sensor/estimate.
            result["first"] = {
                "prefix": digest(
                    [path[: t + 2], path[t + 2][0], path[t + 2][2:], by_tick[t + 2]["estimate"]]
                ),
                "late": by_tick[t],
                "next": by_tick[t + 2],
            }
    return result


def run(folder, index_pin):
    plan = checked(folder / "index.json", index_pin)["plan"]
    check_design(plan)
    rows = []
    for i in range(COUNT):
        result = describe(treatment(plan, i))
        rows.append(result)
        if (i + 1) % WIDTH == 0:
            block = {r["arm"]: r for r in rows[-WIDTH:]}
            for a in ("C", "D"):
                x = block["B"]["first"]
                y = block[a]["first"]
                if x is not None and y is not None:
                    same(x["prefix"], y["prefix"], "unequal first post-miss input")
                    for k in ("before", "candidate", "estimate"):
                        same(x["late"][k], y["late"][k], "unequal first computation")
            print("Described", i + 1, flush=True)
    return {"index": index_pin, "trials": rows}


def compare(summary, report):
    same(summary["index"], report["index"], "wrong confirmation")
    for row, verified in zip(summary["trials"], report["trials"], strict=True):
        for key in ("arm", "controlled", "fixed_history", "fixed_jobs"):
            same(row[key], verified[key], "controlled diagnostic mismatch")
        same(row["trial"], verified["index"], "assignment mismatch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    from .pins import PANEL

    output = run(HERE / "evidence/panel", PANEL)
    if args.save:
        with args.save.open("xb") as stream:
            stream.write(canonical_bytes(output) + b"\n")
    else:
        from .pins import DIAGNOSTICS, REPORT

        same(output, checked(HERE / "evidence/diagnostics.json", DIAGNOSTICS), "fixed runs changed")
        compare(output, checked(HERE / "evidence/report.json", REPORT))

"""Materialize or verify the development-only comparison in a pinned checkout."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

from nisayon.engine.io import canonical_bytes, file_digest

from .evidence import HERE, reconstruct
from .exact import planning
from .rules import FIXED, GROUP, routes
from .simulate import run

SIZES = (230, 300, 460, 600, 690, 720, 900)


def design():
    plans = [planning(n) for n in SIZES]
    available = {
        q: next((p["n"] for p in plans if p["percent"][q]["overall_lower"] >= 0.8), None)
        for q in ("6", "12", "18")
    }
    # This is a variance sensitivity diagnostic. It never discounts the required sample.
    cluster = []
    for rho in (0.0, 0.1, 0.25, 0.5, 1.0):
        effect = 1 + 3 * rho
        cluster.append(
            dict(
                icc=rho,
                variance_factor=effect,
                interval_width_factor=math.sqrt(effect),
                nominal_effective_pairs=300 / effect,
                independent_sessions=75,
            )
        )
    return dict(
        plans=plans,
        first_tested_80_percent_lower=available,
        cluster_size=4,
        cluster=cluster,
        routes={
            name: {str(n): routes(n, a)[-1] for n, a in schedule.items()}
            for name, schedule in (("fixed", FIXED), ("group", GROUP))
        },
    )


def result(data, plan, summary):
    rows = data["rows"]
    valid = [r for r in rows if r["mode"] != "unblocked"]
    quality = {}
    for method in ("fixed", "forced", "group", "betting"):

        def decisions(r, method=method):
            return r["results"][method]

        quality[method] = dict(
            null_pass=all(decisions(r)["null_check"] for r in valid),
            failed_interior=[r["name"] for r in valid if decisions(r)["useful"] is False],
            quality_losses=[r["name"] for r in valid if decisions(r)["matches_quality"] is False],
            charged_pairs=sum(decisions(r)["pairs"] for r in valid),
            charged_hold_pairs=sum(decisions(r)["hold_pairs"] for r in valid),
            complete_cost_per_correct=None,
        )
    if any(r["results"]["fixed"]["raw_disagreement"] for r in rows):
        raise ArithmeticError("deterministic early stop disagrees")
    return dict(
        status="DEVELOPMENT_ONLY",
        reserve="closed",
        deployment="unresolved",
        registration="331c41bfb1c53d294e63fe205e27c3ce1305bef3",
        protocol_sha256=file_digest(HERE / "protocol.json"),
        table_sha256={
            key: hashlib.sha256(canonical_bytes(value) + b"\n").hexdigest()
            for key, value in (("paths", data), ("calibration", plan), ("forward", summary))
        },
        max_one_sided_upper=max(
            a[k] or 0
            for r in valid
            for a in r["results"].values()
            for k in ("false_accept_upper", "false_reject_upper")
        ),
        monitor_budget=0.01,
        max_monitor_upper=max(r["monitor_upper"] for r in valid),
        monitor_pass=all(r["monitor_gate"] for r in valid),
        methods=quality,
        cost_claim="blocked pending matched quality and complete costs",
        unknowns=[
            "actual independent reset law",
            "matched owner intake, setup, reset, failed attempts, review, adoption, maintenance",
            "valuation and model charges",
            "independent incident",
            "independent review",
        ],
    )


def check(folder, name, value, writing):
    path = folder / (name + ".json")
    data = canonical_bytes(value) + b"\n"
    if writing:
        with path.open("xb") as f:
            f.write(data)
    elif path.read_bytes() != data:
        raise ValueError(f"{name} did not reproduce")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="new empty directory for first capture")
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    folder = args.output or HERE
    writing = args.output is not None
    if writing:
        folder.mkdir(exist_ok=False)
    summary = reconstruct()
    check(folder, "forward", summary, writing)
    plan = design()
    check(folder, "calibration", plan, writing)
    outcomes, clocks = run(args.workers)
    check(folder, "paths", outcomes, writing)
    report = result(outcomes, plan, summary)
    check(folder, "decision", report, writing)
    print(
        json.dumps(
            dict(
                portion="synthetic simulation",
                timing=clocks,
                status=report["status"],
                reserve=report["reserve"],
                n115_high=summary["high"],
                sizes=plan["first_tested_80_percent_lower"],
            ),
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()

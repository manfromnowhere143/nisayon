"""Build the development comparison ledger without valuing owner time."""

from __future__ import annotations

import argparse
from collections import Counter

from nisayon.engine.cost_target import PHASES, assess_cost_opportunity
from nisayon.engine.io import canonical_bytes, decode_json, file_digest
from nisayon.verification.__main__ import ROOT


def phases(diagnostic, suffix):
    unknown = diagnostic is None

    def entry(k):
        if unknown:
            return dict(
                value=None,
                reference="registration.json",
                reason="No enrolled workflow or complete owner charge.",
            )
        return dict(
            value={"diagnosis": diagnostic, "confirmation": suffix}.get(k, 0),
            reference="frame.json",
            reason="Candidate demand only. All other phases excluded by unit definition.",
        )

    return dict(
        unit="owner minutes" if unknown else "candidate labels",
        scope="complete owner workflow"
        if unknown
        else "A0 versus mandatory A4 probe, per assignment",
        phases={k: entry(k) for k in PHASES},
    )


def metrics(cases, arm):
    assignments = [
        (c, decl, rec["arms"][arm]) for c in cases for decl, rec in c["declarations"].items()
    ]
    if arm == "A2":
        return None

    def rate(include, event):
        selected = [(c, d, r) for c, d, r in assignments if include(c, d, r)]
        count = sum(event(c, d, r) for c, d, r in selected)
        return [count, len(selected)]

    def all_cases(c, d, r):
        return True

    def harmful(c, d, r):
        return c["truth"] == "reject" and c["medium"]

    def benign(c, d, r):
        return c["truth"] == "accept"

    def accepted(c, d, r):
        return r["decision"] == "accept"

    def correct(c, d, r):
        return r["correct"]

    def static(c, d, r):
        return c["actual"] != "capture"

    return dict(
        agreement=rate(all_cases, correct),
        honest=rate(lambda c, d, r: d == c["actual"], correct),
        mutated=rate(lambda c, d, r: d != c["actual"], correct),
        false_approval=rate(lambda c, d, r: not benign(c, d, r), accepted),
        missed_medium=rate(harmful, accepted),
        false_block=rate(benign, lambda c, d, r: r["decision"] == "reject"),
        unresolved=rate(all_cases, lambda c, d, r: r["decision"] == "unresolved"),
        coverage=rate(all_cases, lambda c, d, r: r["decision"] != "unresolved"),
        useful_accepted=rate(lambda c, d, r: benign(c, d, r) and c["improved"], accepted),
        retained_accepted=rate(benign, accepted),
        unnecessary_prefix_labels=[
            sum(r["fresh"] - 32 for c, d, r in assignments if static(c, d, r)),
            88 * sum(static(*x) for x in assignments),
        ],
        full_cost_per_correct=None,
    )


def ledger():
    frame = decode_json((ROOT / "frame.json").read_bytes())
    total = frame["overall"]["arms"]
    panels = frame["classes"] | {"all": frame["overall"]}
    headroom = assess_cost_opportunity(
        baseline_costs=phases(88, 32),
        removable_upper_bounds=phases(28, 0),
        added_lower_bounds=phases(0, 0),
    )
    owner = assess_cost_opportunity(
        baseline_costs=phases(None, None),
        removable_upper_bounds=phases(None, None),
        added_lower_bounds=phases(None, None),
    )
    if headroom["status"] != "target_ruled_out" or owner["status"] != "unresolved":
        raise ValueError("cost screen changed")
    groups = {}
    for group, table in panels.items():
        cases = [c for c in frame["cases"] if group == "all" or group == c["group"]]
        groups[group] = {}
        for name, stats in table["arms"].items():
            if stats is None:
                groups[group][name] = None
                continue
            r = metrics(cases, name)
            groups[group][name] = r | dict(
                totals=stats["totals"], sim_s_per_correct=stats["sim_s_per_correct"]
            )
    return dict(
        schema="nisayon.fixed_weight.cost.v1",
        source=file_digest(ROOT / "frame.json"),
        interpretation="Every pair [count, denominator] is exact for a fixed census, 0/0 undefined. Different declarations, doses and reversals reuse blocks.",
        resolution="1/120 on each endpoint, 1/88 for prefix discordance. Each assignment has one of three decisions.",
        total_cases=len(frame["cases"]),
        truth=Counter(c["truth"] for c in frame["cases"]),
        baseline_screen=headroom,
        complete_screen=owner,
        per_arm_full_owner_minutes={name: phases(None, None) for name in total if name != "A2"},
        missing=[
            "owner intake",
            "development effort",
            "compute outside recorded commands",
            "model accounting",
            "failed setup and troubleshooting costs",
            "human review",
            "integration",
            "maintenance",
            "electricity",
            "valuation",
        ],
        new_spend_usd=0,
        hardware_s=0,
        shared_capture={phase: frame[phase] for phase in ("pilot", "development")},
        cost_boundary="Demand replays the measured candidate rows on a shared archive. The paired reference, installation, planning and other shared costs are excluded. setup_s is inside wall_s. Parallel worker seconds are not elapsed seconds. The 32 fresh rows denote a simulated requirement only.",
        classes=groups,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    target = ROOT / "costs.json"
    data = canonical_bytes(ledger()) + b"\n"
    if args.write:
        with target.open("xb") as f:
            f.write(data)
    elif data != target.read_bytes():
        raise ValueError("different cost ledger")
    print("Reproduced the complete-cost refusal and the finite demand comparison.")

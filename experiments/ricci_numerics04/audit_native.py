"""Verify native assignments and outcomes, separating clock and solver effects."""

import argparse
import json
from collections import Counter
from pathlib import Path

from experiments.ricci_brain02.evidence import rows_at, sha256, verify_files, write_json
from experiments.ricci_phase03.audit import check_clock, command_difference, source_names

from .prepare_native import PHASE_FREEZE


def audit(frozen, expected, native, original_phase, original_native):
    from ricci_brain.evaluation import evaluate

    if sha256(frozen / "freeze.json") != expected:
        raise ValueError("native freeze differs")
    freeze = json.loads((frozen / "freeze.json").read_text())
    if (
        sha256(original_phase / "freeze.json") != PHASE_FREEZE
        or freeze["original_phase_freeze_sha256"] != PHASE_FREEZE
    ):
        raise ValueError("original phase differs")
    original_freeze = json.loads((original_phase / "freeze.json").read_text())
    cells, comparisons, verified = {}, {}, []
    for variant in ("legacy", "candidate"):
        new_binding = freeze["variants"][variant]
        old_index_path = original_native / variant / "index.json"
        if sha256(old_index_path) != new_binding["original_native_index_sha256"]:
            raise ValueError("old outcome anchor differs")
        traces, indices = {}, {}
        for solver, parent, binding in (
            ("osqp", original_native, original_freeze["variants"][variant]),
            ("piqp", native, new_binding),
        ):
            root = parent / variant
            protocol = json.loads((root / "protocol.json").read_text())
            if sha256(root / "protocol.json") != binding["protocol_sha256"]:
                raise ValueError("protocol differs")
            index = json.loads((root / "index.json").read_text())
            if [{k: r[k] for k in ("id", "group", "config")} for r in index] != protocol[
                "episodes"
            ]:
                raise ValueError("native assignment closure differs")
            identities = source_names(binding["producer_files"])
            source_binding = json.loads((root / "source-binding.json").read_text())
            if source_binding["brain01"] != identities:
                raise ValueError("producer differs")
            if source_binding["protocol_sha256"] != binding["protocol_sha256"] or source_binding[
                "driver_sha256"
            ] != sha256(Path(__file__).parents[1] / "ricci_brain02/campaign.py"):
                raise ValueError("driver or protocol source binding differs")
            indices[solver] = index
            guard_counts, statuses = Counter(), Counter()
            rejected, phase_updates = 0, 0
            for entry in index:
                path = root / entry["id"]
                integrity = verify_files(path, entry["manifest_sha256"])
                for name, digest in identities.items():
                    if sha256(path / "source" / name) != digest:
                        raise ValueError("episode producer differs")
                result = json.loads((path / "result.json").read_text())
                if result != entry["result"]:
                    raise ValueError("indexed outcome differs")
                recomputed = evaluate(
                    json.loads((path / "truth.json").read_text()),
                    json.loads((path / "source/protocol.json").read_text()),
                )
                if any(result[k] != v for k, v in recomputed.items()):
                    raise ValueError("recomputed outcome differs")
                config = json.loads((path / "private-config.json").read_text())
                if any(config[k] != v for k, v in entry["config"].items()):
                    raise ValueError("executed configuration differs")
                rows = rows_at(path)
                traces[solver, entry["id"]] = rows
                guard_counts.update(r["guard"]["mode"] for r in rows)
                statuses.update(r["controller"]["status"] for r in rows)
                rejected += sum(
                    not r["controller"]["ok"] and r["controller"]["status"] != "no_packet"
                    for r in rows
                )
                if variant == "candidate":
                    clock = check_clock(rows)
                    if clock["errors"]:
                        raise ValueError("phase clock obligations failed")
                    phase_updates += clock["checked_updates"]
                verified.append(
                    {
                        "clock": variant,
                        "solver": solver,
                        "case": entry["id"],
                        **integrity,
                        "outcome": result["outcome"],
                        "completed": result["completed"],
                        "censored": result["censored"],
                    }
                )
            cells[f"{variant}-{solver}"] = {
                "episodes": len(index),
                "completed": sum(r["result"]["completed"] for r in index),
                "nominal_completed": sum(
                    r["group"] == "nominal_reproduction" and r["result"]["completed"] for r in index
                ),
                "censored": sum(r["result"]["censored"] for r in index),
                "controller_refusals_after_packet": rejected,
                "before_solver_refusals": sum(
                    count
                    for status, count in statuses.items()
                    if status == "infeasible_braking_envelope"
                    or status.startswith("solver_setup_error:")
                ),
                "rejected_solver_outputs": rejected
                - sum(
                    count
                    for status, count in statuses.items()
                    if status == "infeasible_braking_envelope"
                    or status.startswith("solver_setup_error:")
                ),
                "guard_counts": dict(guard_counts),
                "statuses": dict(statuses),
                "phase_updates_checked": phase_updates,
                "host_policy_deadline_misses": sum(
                    r["result"]["timing"]["host_wall_deadline_misses"] for r in index
                ),
                "cost": json.loads((root / "cost.json").read_text()),
            }
        pairs = []
        for before, after in zip(indices["osqp"], indices["piqp"], strict=True):
            if {k: before[k] for k in ("id", "group", "config")} != {
                k: after[k] for k in ("id", "group", "config")
            }:
                raise ValueError("solver intervention assignments differ")
            pairs.append(
                {
                    "case": before["id"],
                    "before_completed": before["result"]["completed"],
                    "after_completed": after["result"]["completed"],
                    "before_censored": before["result"]["censored"],
                    "after_censored": after["result"]["censored"],
                    "commands": command_difference(
                        traces["osqp", before["id"]], traces["piqp", before["id"]]
                    ),
                }
            )
        lost = [p["case"] for p in pairs if p["before_completed"] and not p["after_completed"]]
        gains = [p["case"] for p in pairs if not p["before_completed"] and p["after_completed"]]
        comparisons[variant] = {
            "gains": gains,
            "losses": lost,
            "pairs": pairs,
            "development_nonregression": not lost
            and cells[f"{variant}-piqp"]["nominal_completed"] == 8,
        }
    return {
        "schema": "ricci.numerics04.native-audit.v1",
        "freeze_sha256": expected,
        "cells": cells,
        "solver_comparisons": comparisons,
        "verified_episodes": verified,
        "promotion": "not_authorized_by_development_evidence",
        "limits": [
            "All assignments are exposed development cases.",
            "Old cells retained, reverified and rescored; new cells executed from reset.",
            "Clock and solver interact; no pure rounding or diagnostic-action effect follows.",
            "Inherited evaluator recomputed; no independent physical measurement.",
            "Offline KKT screen concerns the captured old problems, not every new native problem.",
            "Modeled delivery time remains fixed; host costs do not certify hardware real time.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frozen", type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--native", type=Path, required=True)
    parser.add_argument("--original-phase", type=Path, required=True)
    parser.add_argument("--original-native", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise ValueError("audit output exists")
    write_json(
        args.out,
        audit(args.frozen, args.sha256, args.native, args.original_phase, args.original_native),
    )


if __name__ == "__main__":
    main()

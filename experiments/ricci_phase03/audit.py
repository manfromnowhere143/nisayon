"""Audit frozen producers, native outcomes and sampled-clock obligations offline.

The clock reference is derived from observed runs of consecutive support, not
from LandingClock. Inherited outcome recomputation is not independent metrology.
"""

import argparse
import json
import math
import time
from collections import Counter
from pathlib import Path

from experiments.ricci_brain02.evidence import rows_at, sha256, verify_files, write_json


def check_clock(rows):
    """Return discrepancies without importing or executing the candidate clock."""
    errors, support_ticks, latch_ticks = [], [], []
    last_update, frozen_wait, confirmed_at = None, 0, None
    checked = 0
    for i, row in enumerate(rows):
        if row["tick"] != i or row["t"] != i * 0.02:
            errors.append({"tick": i, "reason": "control_clock"})
        estimate = row["estimate"]
        if estimate is None:
            continue
        record = estimate.get("phase_clock")
        if record is None:
            errors.append({"tick": i, "reason": "missing_clock"})
            continue
        checked += 1
        if last_update is not None and i != last_update + 1:
            support_ticks = []
        if confirmed_at is None and i >= 299:
            supported = (
                estimate["contact_reliable"][0] and row["observation"]["foot_wrench"][0][2] > 20
            )
            if not supported or last_update is None or i != last_update + 1:
                support_ticks = []
            if supported:
                support_ticks.append(i)
            if len(support_ticks) == 3:
                confirmed_at = i
                frozen_wait = i - 299
                latch_ticks.append(i)
        if confirmed_at is None:
            phase, wait = min(i, 299), max(0, i - 299)
            target = min(i + 1, 299)
        else:
            phase, wait = i - frozen_wait, frozen_wait
            target = phase + 1
        expected = {
            "phase_tick": phase,
            "target_tick": target,
            "wait_ticks": wait,
            "confirmations": len(support_ticks),
            "confirmed": confirmed_at is not None,
            "latch_contact": i == confirmed_at,
        }
        if record != expected:
            errors.append({"tick": i, "reason": "sampled_transition", "expected": expected})
        if estimate["task_phase_s"] != phase / 50 or estimate["landing_wait_s"] != wait / 50:
            errors.append({"tick": i, "reason": "interpolation_boundary"})
        if not math.isclose(
            estimate["command_prediction_time_s"], row["t"] + 0.02, rel_tol=0, abs_tol=1e-12
        ):
            errors.append({"tick": i, "reason": "command_delivery_boundary"})
        last_update = i
    return {"checked_updates": checked, "latch_ticks": latch_ticks, "errors": errors}


def command_difference(left, right):
    """Unequal horizons are explicit; compared prefixes are never full equality."""
    output = {"rows": [len(left), len(right)], "common_rows": min(len(left), len(right))}
    for field in ("command", "applied_command"):
        differences = []
        for a, b in zip(left, right, strict=False):
            x, y = a[field]["torque_nm"], b[field]["torque_nm"]
            if len(x) != len(y):
                raise ValueError("actuator dimensions differ")
            differences.append(max(abs(u - v) for u, v in zip(x, y, strict=True)))
        output[field] = {
            "max_abs_torque_difference_nm": max(differences, default=0),
            "first_bit_difference_tick": next((i for i, d in enumerate(differences) if d), None),
            "first_0_1_nm_difference_tick": next(
                (i for i, d in enumerate(differences) if d > 0.1), None
            ),
        }
    return output


def source_names(files):
    names = {Path(name).name: digest for name, digest in files.items()}
    if len(names) != len(files):
        raise ValueError("ambiguous producer basename")
    return names


def audit(frozen, expected, native, historical):
    import numpy as np
    from ricci_brain.evaluation import evaluate
    from ricci_brain.replay import read_json

    started = time.perf_counter()
    if sha256(frozen / "freeze.json") != expected:
        raise ValueError("freeze differs from prospective anchor")
    freeze = read_json(frozen / "freeze.json")
    all_records, by_variant, all_rows = [], {}, {}
    expected_cases = None
    for variant in ("legacy", "candidate"):
        root = native / variant
        binding = freeze["variants"][variant]
        protocol = read_json(root / "protocol.json")
        if sha256(root / "protocol.json") != binding["protocol_sha256"]:
            raise ValueError("protocol mismatch")
        cases = protocol["episodes"]
        if expected_cases is not None and cases != expected_cases:
            raise ValueError("treatment input assignments differ")
        expected_cases = cases
        index = read_json(root / "index.json")
        if [{k: r[k] for k in ("id", "group", "config")} for r in index] != cases:
            raise ValueError("missing, additional, reordered or altered cases")
        sources = source_names(binding["producer_files"])
        recorded_source = read_json(root / "source-binding.json")
        if recorded_source["brain01"] != sources:
            raise ValueError("executed producer differs from freeze")
        if recorded_source["protocol_sha256"] != binding["protocol_sha256"]:
            raise ValueError("source binding protocol mismatch")
        if recorded_source["driver_sha256"] != sha256(
            Path(__file__).parents[1] / "ricci_brain02/campaign.py"
        ):
            raise ValueError("unreviewed campaign driver")
        for row in index:
            episode = root / row["id"]
            integrity = verify_files(episode, row["manifest_sha256"])
            for name, digest in sources.items():
                if sha256(episode / "source" / name) != digest:
                    raise ValueError("episode producer mismatch")
            result = read_json(episode / "result.json")
            if result != row["result"]:
                raise ValueError("indexed outcome mismatch")
            recomputed = evaluate(
                read_json(episode / "truth.json"), read_json(episode / "source/protocol.json")
            )
            if any(result[k] != value for k, value in recomputed.items()):
                raise ValueError("outcome evaluator mismatch")
            config = read_json(episode / "private-config.json")
            if any(config[k] != value for k, value in row["config"].items()):
                raise ValueError("executed configuration mismatch")
            trace = rows_at(episode)
            all_rows[variant, row["id"]] = trace
            item = {
                "variant": variant,
                "id": row["id"],
                "group": row["group"],
                **integrity,
                "outcome": result["outcome"],
                "completed": result["completed"],
                "censored": result["censored"],
                "config": config,
                "command_admission": dict(Counter(r["guard"]["mode"] for r in trace)),
                "host_wall_deadline_misses": result["timing"]["host_wall_deadline_misses"],
            }
            if variant == "candidate":
                item["clock_audit"] = check_clock(trace)
                if item["clock_audit"]["errors"]:
                    raise ValueError(f"clock obligations failed: {row['id']}")
            all_records.append(item)
        by_variant[variant] = index
    pairs = []
    anchor_path = Path(__file__).parents[1] / "ricci_brain02/evidence/index.json"
    historical_anchor = read_json(anchor_path)
    if read_json(historical / "index.json") != historical_anchor:
        raise ValueError("historical index differs from retained repository anchor")
    historic_index = {r["id"]: r for r in historical_anchor}
    for legacy, candidate in zip(by_variant["legacy"], by_variant["candidate"], strict=True):
        name = legacy["id"]
        old = historical / name
        old_integrity = verify_files(old, historic_index[name]["manifest_sha256"])
        if historic_index[name]["config"] != legacy["config"]:
            raise ValueError("historical assignment mismatch")
        left, right = native / "legacy" / name, native / "candidate" / name
        if read_json(left / "private-config.json") != read_json(right / "private-config.json"):
            raise ValueError("complete executed configuration differs across variants")
        with (
            np.load(old / "physics.npz", allow_pickle=False) as a,
            np.load(left / "physics.npz", allow_pickle=False) as b,
        ):
            x, y = a["states"], b["states"]
            exact = x.shape == y.shape and np.array_equal(x, y)
            max_error = float(np.max(abs(x - y))) if x.shape == y.shape else None
        pairs.append(
            {
                "id": name,
                "group": legacy["group"],
                "legacy_outcome": legacy["result"]["outcome"],
                "candidate_outcome": candidate["result"]["outcome"],
                "historical_manifest_sha256": old_integrity["manifest_sha256"],
                "historical_trajectory_exact": exact,
                "historical_max_abs_state_error": max_error,
                "legacy_to_candidate": command_difference(
                    all_rows["legacy", name], all_rows["candidate", name]
                ),
            }
        )
    groups = {}
    for group in sorted({r["group"] for r in all_records}):
        groups[group] = {}
        for variant in by_variant:
            subset = [r for r in all_records if r["group"] == group and r["variant"] == variant]
            groups[group][variant] = {
                "n": len(subset),
                "completed": sum(r["completed"] for r in subset),
                "censored": sum(r["censored"] for r in subset),
                "outcomes": dict(Counter(r["outcome"] for r in subset)),
            }
    regressions = [
        p["id"]
        for p in pairs
        if p["legacy_outcome"] == "successful_setdown"
        and p["candidate_outcome"] != "successful_setdown"
    ]
    action_controls = {
        v: command_difference(all_rows[v, "compound-none"], all_rows[v, "compound-candidate"])
        for v in by_variant
    }
    return {
        "schema": "ricci.phase03.audit.v1",
        "freeze_sha256": expected,
        "audit_source_sha256": sha256(Path(__file__)),
        "native_root": str(native.resolve()),
        "historical_root": str(historical.resolve()),
        "historical_anchor_sha256": sha256(anchor_path),
        "records": all_records,
        "pairs": pairs,
        "strata": groups,
        "historical_exact_reproductions": sum(p["historical_trajectory_exact"] for p in pairs),
        "lost_completions": regressions,
        "action_controls": action_controls,
        "promotion": "rejected_regressions_and_no_fresh_confirmation"
        if regressions
        else "not_promoted_no_fresh_confirmation",
        "cost": {v: read_json(native / v / "cost.json") for v in by_variant},
        "wall_s": time.perf_counter() - started,
        "limitations": [
            "Exposed deterministic simulation cells; no population, hardware or superiority claim.",
            "Outcome recomputation reuses the frozen evaluator, not independent physical truth.",
            "Censored outcomes remain unresolved, not demonstrated failures or safe continuations.",
            "Phase canonicalization can alter floating interpolation before the landing guard.",
            "No fresh confirmation; QP admission and nominal regression remain open gates.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frozen", type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--native", type=Path, required=True)
    parser.add_argument("--historical", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report = audit(args.frozen, args.sha256, args.native, args.historical)
    write_json(args.out, report)
    print(
        json.dumps(
            {
                k: report[k]
                for k in ("strata", "historical_exact_reproductions", "promotion", "wall_s")
            },
            indent=2,
        )
    )

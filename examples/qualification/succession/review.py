"""Recompute the study from saved observations without loading producer code."""

from __future__ import annotations

import argparse
import gzip
import json
import sys
from pathlib import Path

import reference
from reference import check

from nisayon.engine.io import canonical_bytes, decode_json, digest, file_digest
from nisayon.engine.succession_review import BUNDLE, RULE, review_campaign
from nisayon.qualification.bundle import _read_bundle

PIN = "e7dfaa39660e379c30c5ffe03cf17e2de3bfd51ee59eb342d4400fb7f445ebfb"
DEFAULT = (
    Path(__file__).resolve().parents[3] / "docs/experiments/results/succession-2026-12-13/study"
)


def read(path, expected):
    check(file_digest(path) == expected, "wrong external digest " + path.name)
    return decode_json(path.read_bytes())


def _comparator(folder, arm, saved, spec, bindings):
    path = folder / (arm + ".json.gz")
    check(file_digest(path) == saved["sha256"], "changed paired evidence")
    with gzip.open(path) as f:
        data = f.read(16 * 1024 * 1024 + 1)
    check(len(data) <= 16 * 1024 * 1024, "oversized panel")
    frames = decode_json(data)
    check(all(frame["bindings"] == bindings for frame in frames), "unmatched measurement")
    decisions = reference.verify_fixed(frames, spec)
    if arm == "sdk":
        check(
            len(saved["sdk_checks"]) == len(frames)
            and all(
                c["automatic_acceptance"] is False
                and c["deployment_decision"] == "unresolved"
                and c["review_status"] == "verified"
                for c in saved["sdk_checks"]
            ),
            "SDK scope",
        )
    return decisions, [t for frame in frames for t in frame["trials"]]


def _campaign(folder, arm, saved, spec, bindings):
    path = folder / (arm + ".nisayon.zip")
    check(file_digest(path) == saved["bundle_sha256"], "external transport digest")
    report = review_campaign(
        path, expected_checkpoint=saved["checkpoint"], expected_campaign=saved["campaign"]
    )
    check(
        report["contract"]["bindings"] == bindings and report["contract"]["panels"] == spec[arm],
        "different systems or panels",
    )
    check(
        saved["accepted"] == report["accepted"] and report["confirmation"] == saved["confirmation"],
        "final result",
    )
    _, raw, _ = _read_bundle(path, schema=BUNDLE, identity_field="campaign_sha256")
    traces = {}
    history = {}
    for member, blob in raw.items():
        if member in ("assessment.json", "evidence/0000.json"):
            continue
        event = decode_json(blob)
        history[digest(event)] = event
        if event["kind"] == "result" and event["data"]["status"] == "executed":
            traces[event["data"]["start"]] = event["data"]["trace"]
    decisions = []
    attempts = []
    check(len(report["stages"]) == len(spec[arm]) and report["active"] is None, "unclosed study")
    for i, stage in enumerate(report["stages"]):
        if arm == "fixed":
            check(
                stage["artifacts"] == reference.fixed_configs(spec, i),
                "parent or artifact mismatch",
            )
        if i in range(1, len(report["stages"]) - 1):
            check(stage["artifacts"]["candidate"] == spec["stages"][i - 1]["candidate"], "proposal")
        trials = [
            {
                "config": stage["artifacts"][t["role"]],
                "role": t["role"],
                "mm_s": t["mm_s"],
                "trace": traces.pop(t["start"]),
            }
            for t in stage["trials"]
        ]
        reference_vote = reference.assess(
            {
                "kind": stage["kind"],
                "velocities": stage["assigned_mm_s"],
                "trials": trials,
                "configs": stage["artifacts"],
                "bindings": bindings,
            }
        )
        for name in ("status", "failures"):
            check(reference_vote[name] == stage[name], "independent " + name)
        decisions.append(reference_vote)
        attempts.extend(stage["attempts"])
    check(not traces, "unassigned primitive")
    losses = [a for a in attempts if a["status"] == "interrupted"]
    if arm == "live":
        death = saved["death"]
        record = decode_json((folder / "interruption.json").read_bytes())
        check(all(death[k] == v for k, v in record.items()), "interruption record")
        check(
            death["returncode"] == -9
            and death["post_reset_steps"] == 125
            and len(losses) == 1
            and losses[0]["start"] == death["pending"]
            and history[death["pending"]]["previous"] == death["completed_prefix"],
            "unknown attempt",
        )
        pair = report["stages"][2]["attempts"][1:3]
        check(
            [r["attempt"] for r in pair] == [1, 2]
            and pair[0] == losses[0]
            and pair[1]["condition"] == losses[0]["condition"]
            and pair[1]["slot"] == 1
            and pair[1]["execution"] == "repeat_after_loss",
            "improper retry",
        )
    else:
        check(not losses, "unexpected loss")
    return decisions, attempts


def review(folder, expected):
    index = read(folder / "index.json", expected)
    freeze = read(folder / "freeze.json", index["freeze"])
    spec = freeze["spec"]
    check(reference.sha(spec["rules"]) == digest(RULE), "assessment changed")
    check(freeze["files"]["reference.py"] == file_digest(Path(reference.__file__)), "wrong scorer")
    arms = (
        ["full", "conventional", "sdk", "fixed", "live"] if freeze["mode"] == "study" else ["smoke"]
    )
    check(set(index["arms"]) == set(arms), "missing arm")
    result = {}
    fixed = None
    for arm in arms:
        saved = read(folder / (arm + ".json"), index["arms"][arm])
        method = _campaign if arm in ("fixed", "live", "smoke") else _comparator
        decisions, attempts = method(folder, arm, saved, spec, freeze["bindings"])
        check(canonical_bytes(decisions) == canonical_bytes(saved["decisions"]), "different votes")
        if arm == "full":
            fixed = decisions
        if arm not in ("live", "smoke"):
            check(decisions == fixed, "fixed-stream disagreement")
        assigned = sum(len(d["readings"]) for d in decisions)
        missing = [
            (i, t["velocity"], t["role"])
            for i, d in enumerate(decisions)
            for t in d["readings"]
            if t["metrics"] is None
        ]
        panel = spec["live" if arm == "live" else "fixed"]
        check(missing == ([] if arm == "smoke" else [(5, panel[5][0], "candidate")]), "missingness")
        check(len(attempts) == assigned + (arm == "live"), "unaccounted attempts")
        cost = saved["cost"]
        result[arm] = {
            "verdicts": [d["status"] for d in decisions],
            "assigned": assigned,
            "attempts": len(attempts),
            "complete_observations": assigned - len(missing),
            "missing": missing,
            "wall_s": cost["inclusive"]["wall_ns"] / 1e9,
            "cpu_s": (cost["inclusive"]["cpu_ns"] + cost["inclusive"]["child_cpu_ns"]) / 1e9,
            "reset_s": sum(t["cost"]["reset_ns"] for t in attempts if t["cost"]) / 1e9,
        }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, default=DEFAULT)
    parser.add_argument("--sha256", default=PIN)
    args = parser.parse_args()
    result = review(args.folder, args.sha256)
    check(
        not {
            "mujoco",
            "nisayon.engine.slider_native",
            "nisayon.engine.succession",
            "comparison",
        }.intersection(sys.modules),
        "unexpected producer import",
    )
    print(json.dumps(result, indent=2))

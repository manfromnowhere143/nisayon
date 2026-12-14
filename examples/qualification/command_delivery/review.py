"""Reconstruct the G1 decision from public evidence, without simulation code."""

import argparse
import gzip
import hashlib
import json
import secrets
import zlib
from collections import Counter
from pathlib import Path

from nisayon.engine.contact_rules import pin, require, same
from nisayon.engine.io import decode_json, digest, file_digest

from .compare import compare_clocks, counterfactuals, paired_records, study, summarize, terminal
from .handover import MODES
from .packet import read
from .plan import CASES, METHODS, grid
from .propagation_review import next_release

ROOT = Path(__file__).resolve().parents[3] / "docs/experiments/results"
PACKET = ROOT / "command-delivery-2026-12-14"
PRIOR = ROOT / "contact-transition-2026-12-14"
INDEX = "0f06ec1c4329705cd6f9af333da62a04a6ed82b5b2c56be8997c5c4388443ed8"


INSTALLED = "56c49917c31dd94b1c9219a920f99053128babf9c8e96b1fa9f9501c885b898a"
INERTIAL = {
    "propagation": "8822a759ab87dfa38638228cdf04558d8381f64effef2b9f3b2ba91a0472ecf1",
    "neighbors": "2afe974d59c94bbc7a56907aa0525f3b8f9a9bc14361bb0745f5f8a6d9bdb827",
}


def installed(folder=PACKET):
    """Check the two external repeats independently of the 158-trial decision."""

    def index(name, expected):
        raw = (folder / name).read_bytes()
        same(hashlib.sha256(raw).hexdigest(), expected, "unexpected comparison pin")
        return decode_json(raw)

    def panel(name, sha):
        signals = []

        def capture(trial):
            commands = [
                [e["sensor"], e["source"], e["torque"], e["release"]] for e in trial["events"]
            ]
            signals.append(digest([commands, trial["states"], trial["trace"]["rows"]]))

        report = read(folder / (name + ".nisayon.zip"), sha, observe=capture)
        return report, signals

    original = index("index.json", INDEX)
    repeat = index("installed.json", INSTALLED)
    cases = []
    for phase in ("observation", "landing"):
        old, first = panel(phase, original[phase]["sha256"])
        new, second = panel("installed-" + phase, repeat[phase]["sha256"])
        same(old["plan"], new["plan"], "changed repeat assignment")
        same(first, second, "changed repeat trajectory")
        require(len(first) == 8 and old["plan"]["phase"] == phase, "wrong repeat panel")
        for left, right in zip(old["trials"], new["trials"], strict=True):
            for key in ("request", "hashes", "task", "end"):
                same(left[key], right[key], "different repeat result")
            a, b = left[phase], right[phase]
            for key in ("available_ns", "matches_prediction"):
                same(a[key], b[key], "different prediction or allowance")
            cases.append(
                {
                    "phase": phase,
                    "tick": a["tick"],
                    "update": a.get("update"),
                    "defer": a.get("defer"),
                    "budget_ns": a["available_ns"],
                    "initial_ns": a["cost_ns"],
                    "repeat_ns": b["cost_ns"],
                    "fit_changed": a["fits"] != b["fits"],
                    "initial": next_release(a),
                    "repeat": next_release(b),
                }
            )
    return cases


def inertial(folder=PACKET, *, full=False):
    result = {}
    for phase, sha in INERTIAL.items():
        panel = read(folder / (phase + ".nisayon.zip"), sha)
        same(panel["plan"]["phase"], phase, "wrong inertial panel")
        arms = {}
        for op in ("stamp", "held", "current", "full"):
            rows = [t for t in panel["trials"] if t["request"]["operation"] == op]
            cases = [t["propagation"] for t in rows]
            arms[op] = {
                "outcomes": dict(Counter(r["outcome"] for r in cases)),
                "missed_updates": [r["tick"] for r in cases if not r["fits"]],
                "host_misses": sum(len(r["host_misses"]) for r in rows),
                "matched_full": sum("filter" in r["matches"] for r in cases),
                "noncompletions": [r["tick"] for r in cases if r["outcome"] != "supported"],
            }
            if full:
                arms[op]["summary"] = summarize(rows)
                arms[op]["cases"] = [r | {"if_charged": next_release(r)} for r in cases]
        result[phase] = {"trials": len(panel["trials"]), "arms": arms}
    return result


def compare(folder, archives, prior=PRIOR):
    captures = {"fixed": [], "measured": []}
    fixed, measured, challenge = (
        read(
            folder / (k + ".nisayon.zip"),
            pin(archives[k]["sha256"]),
            observe=(lambda trial, key=k: captures[key].append(paired_records(trial)))
            if k in captures
            else None,
        )
        for k in ("fixed", "measured", "challenge")
    )
    same(challenge["plan"]["phase"], "challenge", "wrong injected block")
    same(challenge["plan"]["bindings"], fixed["plan"]["bindings"], "different challenge runtime")
    result = study(fixed, measured, prior)
    result["clocks"] = compare_clocks(fixed, measured, captures)
    result["injections"] = counterfactuals(fixed, challenge)
    result["challenge_cost"] = summarize(challenge["trials"])
    return result


def distinct_seeds(panel):
    exposed = {case["condition"]["seed"] for case in CASES}
    require(exposed.isdisjoint({case["seed"] for case in panel}), "previously used reset seed")


def reserve(comparison, path):
    from nisayon.engine.declarations import _write_once

    require(comparison["winner"] is not None, "no eligible method")
    panel = [{"mass_g": m, "seed": secrets.randbits(32)} for m in [160, 190, 210, 240]]
    distinct_seeds(panel)
    grid("confirm", winner=comparison["winner"], panel=panel)
    _write_once(
        path, {"selection": digest(comparison), "winner": comparison["winner"], "panel": panel}
    )


def recompute(folder=PACKET, expected=INDEX, prior=PRIOR):
    same(file_digest(folder / "index.json"), pin(expected), "unexpected study pin")
    archives = decode_json((folder / "index.json").read_bytes())
    result = compare(folder, archives, prior)
    wanted = {
        "fixed",
        "measured",
        "challenge",
        "window",
        "handover",
        "carry",
        "observation",
        "landing",
    }
    if result["winner"]:
        wanted.add("confirm")
        report = read(folder / "confirm.nisayon.zip", archives["confirm"]["sha256"])
        same(report["plan"]["phase"], "confirm", "wrong confirmation block")
        distinct_seeds(report["plan"]["panel"])
        result["confirmation"] = terminal(result, report)
    else:
        result["confirmation"] = "not_opened"
    same(sorted(archives), sorted(wanted), "missing or extra evidence")
    window = read(folder / "window.nisayon.zip", archives["window"]["sha256"])
    same(window["plan"]["phase"], "window", "wrong stress study")
    result["window"] = {}
    for method in METHODS:
        rows = [x for x in window["trials"] if x["request"]["method"] == method]
        result["window"][method] = {
            **summarize(rows),
            "predicted_expiry": sum(r["test"] == "forced_expiry" for r in rows),
            "cases": [
                {
                    "case": x["request"]["case"],
                    "tick": x["request"]["stall"],
                    "test": x["test"],
                    "prior": x["request"]["prediction"]["prior_refusals"],
                    "admitted_on_resume": x["first_available_admitted"],
                    "task": x["task"]["outcome"],
                    "end": x["end"],
                    "ticks": x["task"]["ticks"],
                    "violations": x["task"]["violations"],
                }
                for x in rows
            ],
        }
    handover = read(folder / "handover.nisayon.zip", archives["handover"]["sha256"])
    same(handover["plan"]["phase"], "handover", "wrong pending-input block")
    result["pending"] = pending_report(handover)
    cross = read(folder / "carry.nisayon.zip", archives["carry"]["sha256"])
    same(cross["plan"]["phase"], "carry", "wrong state interventions")
    result["carry"] = {
        "summary": summarize(cross["trials"]),
        "shadow_ns": sum(x["switch"]["shadow_ns"] for x in cross["trials"]),
        "matrix": [x["switch"] for x in cross["trials"]],
    }
    reduced = read(folder / "observation.nisayon.zip", archives["observation"]["sha256"])
    same(reduced["plan"]["phase"], "observation", "wrong estimator study")
    result["observation"] = {
        "summary": summarize(reduced["trials"]),
        "cases": [x["observation"] for x in reduced["trials"]],
    }
    phase = read(folder / "landing.nisayon.zip", archives["landing"]["sha256"])
    same(phase["plan"]["phase"], "landing", "wrong landing study")
    result["landing"] = {
        "summary": summarize(phase["trials"]),
        "cases": [x["landing"] for x in phase["trials"]],
    }
    result["returned"] = (
        sum(m["trials"] for group in result["arms"].values() for m in group.values())
        + result["challenge_cost"]["trials"]
        + len(window["trials"])
        + len(handover["trials"])
        + len(cross["trials"])
        + len(reduced["trials"])
        + len(phase["trials"])
        + (len(report["trials"]) if result["winner"] else 0)
    )
    return result


def pending_report(report):
    rows = report["trials"]
    modes = {}
    for name in MODES:
        part = [r for r in rows if r["request"]["schedule"] == name]
        require(len(part) == 7, "incomplete matched delays")
        modes[name] = {
            **summarize(part),
            "held_ns": sum(x["wait_ns"] for x in part),
            "max_age_ns": max(x["max_edge_age_ns"] for x in part),
        }
    cases = []
    for i in range(0, len(rows), len(MODES)):
        group = rows[i : i + len(MODES)]
        witness = group[0]
        one = witness["request"]
        alternatives = {}
        for row in group:
            req = row["request"]
            same(
                [req["origin"], req["late"], row["room_ns"]],
                [one["origin"], one["late"], witness["room_ns"]],
                "unmatched interruption",
            )
            alternatives[req["schedule"]] = {
                "state": row["first_state"],
                "issued": row["first_issued"],
                "observed_ns": row["first_policy_ns"],
                "outcome": row["task"]["outcome"],
                "ticks": row["task"]["ticks"],
                "end": row["end"],
                "violations": row["task"]["violations"],
                "discarded_after_anchor": [t for t in row["discarded"] if t > req["late"]],
                "skipped_after_anchor": [t for t in row["skips"] if t > req["late"]],
            }
        cases.append(
            {
                "origin": one["origin"],
                "tick": one["late"],
                "late_ns": one["prefix_ns"][-1],
                "room_ns": witness["room_ns"],
                "arms": alternatives,
            }
        )
    return {"costs": modes, "cases": cases}


def brief(report):
    return {
        "trials": report["returned"],
        "landing": {
            "trajectory_matches": sum(x["matches_prediction"] for x in report["landing"]["cases"]),
            "attempts": len(report["landing"]["cases"]),
            "overruns": sum(not x["fits"] for x in report["landing"]["cases"]),
        },
        "filter_only": [x for x in report["observation"]["cases"] if x["update"]],
        "state_cross": {
            str(k): [row["outcome"] for row in report["carry"]["matrix"] if row["tick"] == k]
            for k in sorted({x["tick"] for x in report["carry"]["matrix"]})
        },
        "state_order": ["earlier/earlier", "earlier/updated", "updated/earlier", "updated/updated"],
        "pending": {name: v["outcomes"] for name, v in report["pending"]["costs"].items()},
        "winner": report["winner"],
        "confirmation": report["confirmation"],
        "matched_overruns": {
            m: {"outcomes": s["outcomes"], "forced_expiry": s["predicted_expiry"]}
            for m, s in report["window"].items()
        },
        "arms": {
            phase: {
                name: {
                    k: v
                    for k, v in arm.items()
                    if k
                    in ("trials", "outcomes", "interventions", "peak_ns", "discarded", "skipped")
                }
                for name, arm in methods.items()
            }
            for phase, methods in report["arms"].items()
        },
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--archive", type=Path)
    mode.add_argument("--installed", action="store_true")
    mode.add_argument("--inertial", action="store_true")
    parser.add_argument("--sha256")
    args = parser.parse_args()
    if bool(args.archive) != bool(args.sha256):
        parser.error("supply --archive and --sha256 together")
    try:
        if args.installed:
            cases = installed()
            changed = [c for c in cases if c["fit_changed"]]
            result = {
                "matched": len(cases),
                "fit_changes": len(changed),
                "cases": cases if args.full else changed,
            }
        elif args.inertial:
            result = inertial(full=args.full)
        elif args.archive:
            result = read(args.archive, pin(args.sha256))
            if not args.full:
                result = {"phase": result["plan"]["phase"], **summarize(result["trials"])}
        else:
            result = recompute()
            if not args.full:
                result = brief(result)
    except (
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        ArithmeticError,
        EOFError,
        gzip.BadGzipFile,
        zlib.error,
        AttributeError,
    ) as exc:
        print(json.dumps({"review": "invalid", "reason": str(exc)}))
        return 1
    except OSError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

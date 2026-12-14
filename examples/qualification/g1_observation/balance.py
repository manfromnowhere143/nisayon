"""Supplementary simulation controls. Only binary histories enter the main comparison."""

import argparse
import json
import math
import sys
from pathlib import Path

from examples.qualification.command_delivery.audit import check_sources
from examples.qualification.g1_latch import audit
from examples.qualification.g1_latch import review as previous
from nisayon.engine.contact_rules import integer, pin, require, same
from nisayon.engine.io import canonical_bytes, decode_json, digest
from nisayon.qualification.bundle import MAX_PAYLOAD_BYTES, _read_bundle
from nisayon.qualification.models import fields

from . import plan

FOLDER = Path(__file__).resolve().parents[3] / "docs/experiments/results/g1-observation-2026-12-14"
PIN = "204f77a128042687524e772b6ecb4176e408b454f7151630670906a93f04f01d"


def reconstruct(row):
    """Reconstruct a single coordinate solely from saved dynamics terms."""
    fields(
        row,
        {"time_ns", "mass_row", "acceleration", "bias", "passive", "constraint", "external_max"},
    )
    mass, acc = row["mass_row"], row["acceleration"]
    require(
        isinstance(mass, list) and isinstance(acc, list) and len(mass) == len(acc) == 42,
        "wrong dynamics dimension",
    )
    terms = [row["bias"], row["passive"], row["constraint"], row["external_max"]]
    require(
        all(type(x) is float and math.isfinite(x) for x in mass + acc + terms), "bad dynamics value"
    )
    require(row["external_max"] == 0, "external load outside balance")
    return math.fsum(x * y for x, y in zip(mass, acc, strict=True)) + terms[0] - terms[1] - terms[2]


def verify_balance(rows, window):
    require(len(rows) == len(window) == 10, "incomplete measurement")
    estimates = []
    for i, row in enumerate(rows):
        same(row["time_ns"], plan.ORIGIN + (i + 1) * plan.STEP, "misaligned balance")
        estimates.append(reconstruct(row))
    command = window[0][3][plan.MOTOR]
    same(max(range(29), key=lambda j: abs(window[0][3][j])), plan.MOTOR, "reference axis changed")
    require(abs(command) > 0, "unexcited coordinate")
    direct = [w[4][plan.MOTOR] for w in window]
    residual = max(abs(x - y) for x, y in zip(estimates, direct, strict=True))
    require(residual <= abs(command) / plan.PPM, "drive and balance disagree")
    return {
        "max_error_Nm": residual,
        "balance_uNm": [round(v * plan.PPM) for v in estimates],
        "direct_uNm": [round(v * plan.PPM) for v in direct],
    }


def derive(payload):
    files = dict(payload)
    size = 0

    def take(name):
        nonlocal size
        raw = files.pop("evidence/" + name)
        if name.endswith(".gz"):
            raw = previous._expand(raw)
        size += len(raw)
        require(size <= MAX_PAYLOAD_BYTES, "oversized observations")
        return decode_json(raw)

    spec = take("plan.json")
    check_sources(
        spec["bindings"],
        **previous.SOURCES,
        observer="1c333705bbbcc2f72fd243adf68a1882ab408f61583312486faad0e6790e6f61",
        loss_plan="e0a52fcab67b3642425c0c0ec2ab7a49cddc1aac8a79fced35ffb572d614dc6c",
    )
    expected, frame = plan.manifest(spec["bindings"], spec["run_id"])
    same(spec, expected, "changed partial loss assignments")
    parent = previous.parent_record(spec)
    original = previous.read(previous.FOLDER / "retry.nisayon.zip", previous.PINS["retry"])
    trials = []
    for i, slot in enumerate(spec["assignments"]):
        req = take(f"{i:02}.start.json")
        same(req, plan.previous.request(spec, i), "wrong trial")
        result = take(f"{i:02}.result.json.gz")
        terms = result.pop("balance")
        partial = plan.profile(slot) if 0 < slot["loss_ppm"] < plan.PPM else None
        report = audit.verify(req, result, frame, parent, partial_ppm=partial)
        observed = verify_balance(terms, result["window"])
        if i in (0, 9, 10):
            prior = original["trials"][{0: 0, 9: 15, 10: 16}[i]]
            for key in ("application", "hashes", "task", "state_after_interval"):
                same(report[key], prior[key], "binary control differs from N107")
        trials.append(
            {
                "profile": slot["profile"],
                "signals": observed,
                "task": report["task"],
                "cost": report["cost"],
                "steps": report["application"]["steps"],
                "drive": report["application"]["drive"],
                "hashes": report["hashes"],
                "host_misses": report["host_misses"],
            }
        )
    cost = integer(fields(take("cost.json"), {"elapsed_ns"})["elapsed_ns"], 1, 10**15)
    require(
        sum(row["cost"]["total_ns"] for row in trials) <= cost and not files,
        "frame cost or membership",
    )
    return {"plan": spec, "trials": trials, "elapsed_ns": cost, "confirmation": "not_opened"}


def read(path, expected):
    index, payload, actual = _read_bundle(path, schema=plan.SCHEMA)
    same(actual, pin(expected), "wrong external pin")
    saved = payload.pop("assessment.json")
    report = derive(payload)
    same(index["plan_sha256"], digest(report["plan"]), "wrong plan pin")
    require(saved == canonical_bytes(report), "assessment differs from recomputation")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", nargs=2, type=Path)
    args = parser.parse_args()
    try:
        if args.export:
            from examples.qualification.actuator_receipt.export import export_checked

            value = export_checked(*args.export, schema=plan.SCHEMA, derive=derive, read=read)
        else:
            value = read(FOLDER / "balance.nisayon.zip", PIN)
        print(json.dumps(value, indent=2, allow_nan=False))
    except (TypeError, ValueError, KeyError, IndexError, OverflowError, EOFError) as exc:
        print("Invalid acquisition", exc, file=sys.stderr)
        return 1
    except OSError as exc:
        print("Transfer failed", exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

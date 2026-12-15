"""Freeze calibration selection before scoring external displacement references.

Records are supplied by the experiment custodian. These controls cannot certify
an inverse map, independence of the reference, or the stated measurement error.
"""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from nisayon.engine.io import decode_json, digest
from nisayon.instrumentation.measurement import BoundedObservation, compare_upper_bound
from nisayon.qualification.models import fields, identifier, label

FITS = ("brown4", "constrained", "flexible")
OUTCOMES = ("supported", "rejected")
UNKNOWN = "unresolved"


def _pin(value):
    if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value):
        raise ValueError("expected SHA-256")
    return value


def _natural(value):
    if type(value) is not int or value < 0:
        raise ValueError("expected a nonnegative integer")
    return value


def _panel(values):
    if (
        not isinstance(values, list)
        or not values
        or len({identifier(v) for v in values}) != len(values)
    ):
        raise ValueError("need a nonempty panel of distinct assignments")
    return set(values)


def _distinct(pins):
    if len({_pin(pin) for pin in pins}) != len(pins):
        raise ValueError("repeated acquisition or source")


def commit(plan):
    fields(plan, {"kind", "methods", "frame", "limit_um", "train", "validation", "test"})
    if plan["kind"] not in ("demonstration", "prospective"):
        raise ValueError("unknown scope")
    label(plan["frame"], "frame")
    _natural(plan["limit_um"])
    methods = fields(
        plan["methods"],
        {"region", "support", "detector", "fits", "inverse", "reference", "bounds", "schedule"},
    )
    for pin in methods.values():
        _pin(pin)
    ids = [_panel(plan[split]) for split in ("train", "validation", "test")]
    if sum(map(len, ids)) != len(set.union(*ids)):
        raise ValueError("overlapping splits")
    return digest(plan)


def select(plan, calibration, expected_plan):
    if commit(plan) != expected_plan:
        raise ValueError("changed acquisition plan")
    fields(calibration, {"plan", "captures", "models"})
    if calibration["plan"] != expected_plan:
        raise ValueError("calibration from a different plan")
    captures = fields(calibration["captures"], set(plan["train"] + plan["validation"]))
    _distinct(list(captures.values()))
    models = fields(calibration["models"], set(FITS))
    totals = {}
    for name in FITS:
        m = fields(models[name], {"fit", "coverage", "certificate", "residuals"})
        _pin(m["fit"])
        _pin(m["certificate"])
        if m["coverage"] not in ("unique", "invalid", "unknown"):
            raise ValueError("unknown inverse status")
        # Same point set and number per view fixed in the schedule. Missing views
        # make a fit ineligible. Never shrink a denominator to improve a ranking.
        rows = fields(m["residuals"], set(plan["validation"]))
        values = [_natural(v) for v in rows.values() if v is not None]
        totals[name] = sum(values) if len(values) == len(rows) else None
    eligible = [n for n in FITS if totals[n] is not None]
    covered = [n for n in eligible if models[n]["coverage"] == "unique"]
    return {
        "plan": expected_plan,
        "calibration": digest(calibration),
        "sum_squared": totals,
        "arms": {
            "rms": min(eligible, key=totals.get, default=None),
            "region": min(covered, key=totals.get, default=None),
            "brown4": "brown4",
            "constrained": "constrained",
        },
    }


def _read(row, plan, raw, method, calibration):
    fields(row, {"status", "lower_um", "upper_um"})
    lo, hi = row["lower_um"], row["upper_um"]
    if row["status"] == "observed":
        _natural(lo)
        _natural(hi)
    elif lo is not None or hi is not None:
        raise ValueError("missing reading with fabricated bounds")
    spec = dict(measurand="absolute displacement", unit="um", frame=plan["frame"])
    reading = BoundedObservation(
        **spec,
        lower=lo,
        upper=hi,
        method=method,
        calibration_sha256=calibration,
        raw_sha256=raw,
        status=row["status"],
    )
    return compare_upper_bound(reading, maximum=plan["limit_um"], **spec)


def freeze(plan, calibration, expected_selection, predictions):
    selection = select(plan, calibration, commit(plan))
    if digest(selection) != expected_selection:
        raise ValueError("calibration selection changed")
    fields(predictions, {"selection", "trials"})
    if predictions["selection"] != expected_selection:
        raise ValueError("predictions from a different selection")
    trials = fields(predictions["trials"], set(plan["test"]))
    captures = list(calibration["captures"].values())
    for row in trials.values():
        fields(row, {"capture", "readings"})
        captures.append(row["capture"])
        for name, reading in fields(row["readings"], set(FITS)).items():
            _read(reading, plan, row["capture"], name, calibration["models"][name]["fit"])
    _distinct(captures)
    return digest(predictions)


def _losses(answer, truth):
    return {
        "wrong": int(answer != UNKNOWN and answer != truth),
        "false_accept": int(answer == "supported" and truth == "rejected"),
        "correct": int(answer == truth),
    }


def score(plan, calibration, predictions, expected_predictions, references):
    if freeze(plan, calibration, predictions["selection"], predictions) != expected_predictions:
        raise ValueError("predictions changed before scoring")
    selection = select(plan, calibration, commit(plan))
    fields(references, set(plan["test"]))
    captures = list(calibration["captures"].values())
    metrics = {
        arm: Counter(
            assigned=len(references),
            correct=0,
            wrong=0,
            false_accept=0,
            decided=0,
            ambiguous_reference=0,
            abstained=0,
        )
        for arm in selection["arms"]
    }
    worst = Counter()
    paired = {}
    for key in plan["test"]:
        row = predictions["trials"][key]
        ref = fields(references[key], {"capture", "reading"})
        captures.extend([row["capture"], ref["capture"]])
        truth = _read(
            ref["reading"], plan, ref["capture"], "external", plan["methods"]["reference"]
        )
        answers = {}
        for arm, name in selection["arms"].items():
            answer = UNKNOWN
            reason = "no_eligible_fit"
            if name is not None:
                reading = row["readings"][name]
                answer = _read(
                    reading, plan, row["capture"], name, calibration["models"][name]["fit"]
                )
                reason = reading["status"] if reading["status"] != "observed" else "overlap"
            answers[arm] = answer
            summary = metrics[arm]
            if answer == UNKNOWN:
                summary["abstained"] += 1
                summary["abstained_" + reason] += 1
            else:
                summary["decided"] += 1
            if truth == UNKNOWN:
                summary["ambiguous_reference"] += 1
            else:
                summary.update(_losses(answer, truth))
        paired[key] = {"reference": truth, **answers}
        # Enumerate the two possible truths for each unknown. Optimize each
        # count difference separately over the Cartesian product by additivity.
        candidates = OUTCOMES if truth == UNKNOWN else (truth,)
        delta = []
        for t in candidates:
            a, b = (_losses(answers[arm], t) for arm in ("region", "rms"))
            delta.append({k: a[k] - b[k] for k in a})
        for metric in delta[0]:
            extreme = min if metric == "correct" else max
            worst[metric] += extreme(d[metric] for d in delta)
    _distinct(captures)
    region, rms = metrics["region"], metrics["rms"]
    improved = (
        region["wrong"] < rms["wrong"]
        and region["correct"] >= rms["correct"]
        and region["false_accept"] <= rms["false_accept"]
    )
    robust = (
        improved
        and region["correct"] > 0
        and worst["wrong"] < 0
        and worst["correct"] >= 0
        and worst["false_accept"] <= 0
    )
    return {
        "kind": plan["kind"],
        "selection": selection,
        "predictions": expected_predictions,
        "references": digest(references),
        "paired": paired,
        "counts": metrics,
        "worst_region_minus_rms": worst,
        "meets_count_rule": improved,
        "survives_all_reference_completions": robust,
        "deployment_decision": "unresolved",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("commit", "select", "freeze", "score"))
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument("--pin")
    args = parser.parse_args()
    n = ("commit", "select", "freeze", "score").index(args.action) + 1
    if len(args.files) != n or (n > 1) != bool(args.pin):
        parser.error("supply one file per completed step and the preceding digest after commit")
    data = [decode_json(p.read_bytes()) for p in args.files]
    if n == 1:
        print(commit(*data))
    elif n == 2:
        selection = select(*data, args.pin)
        print(json.dumps({"selection": selection, "pin": digest(selection)}, indent=2))
    elif n == 3:
        print(freeze(*data[:2], args.pin, data[2]))
    else:
        print(json.dumps(score(*data[:3], args.pin, data[3]), indent=2))


if __name__ == "__main__":
    main()
